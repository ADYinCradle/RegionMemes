package dev.beatjapgun.power.io;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.BiPredicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;

/** Loaded belts only. Electrical contacts are sinks, never edges of the power grid. */
public final class BeltLines {
    private final Map<BlockPos, ConveyorBeltEntity> loaded = new HashMap<>();
    private final Set<ConveyorBeltEntity> active = new HashSet<>();
    private final List<Line> lines = new ArrayList<>();
    private final Map<BlockPos, List<Line>> contacts = new HashMap<>();
    private final Map<BlockPos, List<Feed>> feeds = new HashMap<>();
    private boolean dirty;
    ConveyorConfig config = ConveyorConfig.current;
    long advancing = Long.MIN_VALUE;

    public static final class Line {
        private final List<ConveyorBeltEntity> segments = new ArrayList<>();
        private boolean running, paid;
        private Boolean fast;

        public boolean needsPower() { return running && !paid; }
        public void supplied() { paid = true; }

        private void update(ServerLevel level) {
            if (fast == null || fast != paid) {
                fast = paid;
                for (var belt : segments) belt.updateSpeed(level, paid);
            }
            paid = false;
        }
    }

    public record Feed(BlockPos contact, Line line) {}

    void attach(ConveyorBeltEntity belt) {
        loaded.put(belt.getBlockPos(), belt);
        activityChanged(belt);
        invalidate();
    }

    void detach(ConveyorBeltEntity belt) {
        if (loaded.remove(belt.getBlockPos(), belt)) {
            active.remove(belt);
            invalidate();
        }
    }

    void activityChanged(ConveyorBeltEntity belt) {
        if (belt.empty()) active.remove(belt);
        else active.add(belt);
    }

    public void invalidate() { dirty = true; }
    public void clearRoutes() { feeds.clear(); }
    public boolean hasContacts() { return !contacts.isEmpty(); }
    public int cost() { return config.lineCost(); }

    public List<Feed> feeds(BlockPos source, Set<BlockPos> reachable) {
        return feeds.computeIfAbsent(source, key -> {
            var result = new ArrayList<Feed>();
            for (var pos : reachable) {
                var connected = contacts.get(pos);
                if (connected != null) for (var line : connected) result.add(new Feed(pos, line));
            }
            return result;
        });
    }

    public void prepare(ServerLevel level, BiPredicate<BlockPos, Direction> gridContact) {
        // Apply a reload once per level, before power distribution and parcel movement.
        var previous = config;
        config = ConveyorConfig.current;
        if (config != previous) {
            for (var belt : active) if (belt.step(previous) != belt.step(config)) belt.notifySpeed();
        }
        if (!dirty) return;
        dirty = false;
        contacts.clear();
        clearRoutes();
        lines.clear();
        for (var belt : loaded.values()) belt.refresh(level);
        var connected = new HashMap<ConveyorBeltEntity, List<ConveyorBeltEntity>>();
        for (var belt : loaded.values()) connected.put(belt, new ArrayList<>(2));
        for (var belt : loaded.values()) {
            belt.link(loaded);
            for (var exit : belt.exits) {
                if (exit.next == null) continue;
                connected.get(belt).add(exit.next);
                connected.get(exit.next).add(belt);
            }
        }
        // Power follows every physical connection, independent of a parcel's chosen exit.
        var pending = new ArrayDeque<ConveyorBeltEntity>();
        for (var start : loaded.values()) {
            if (!connected.containsKey(start)) continue;
            var line = new Line();
            lines.add(line);
            var taps = new HashSet<BlockPos>();
            pending.add(start);
            while (!pending.isEmpty()) {
                var belt = pending.removeFirst();
                var neighbors = connected.remove(belt);
                if (neighbors == null) continue;
                pending.addAll(neighbors);
                line.segments.add(belt);
                line.running |= !belt.stopped;
                for (var side : Direction.values()) {
                    var neighbor = belt.getBlockPos().relative(side);
                    if (gridContact.test(neighbor, side) && taps.add(neighbor))
                        contacts.computeIfAbsent(neighbor, key -> new ArrayList<>()).add(line);
                }
            }
        }
    }

    public void tick(ServerLevel level) {
        for (var line : lines) line.update(level);
        if (active.isEmpty()) return;
        // Release downstream space first, including when the active run spans chunks.
        long now = level.getGameTime();
        advancing = now;
        var pending = new ArrayDeque<ConveyorBeltEntity>();
        for (var start : List.copyOf(active)) {
            for (var belt = start; belt != null && !belt.empty() && belt.visited != now; belt = belt.next()) {
                belt.visited = now;
                pending.push(belt);
            }
            while (!pending.isEmpty()) {
                var belt = pending.pop();
                belt.advance(level, now, level.shouldTickBlocksAt(ChunkPos.pack(belt.getBlockPos())) ? belt.step(config) : 0);
            }
        }
        advancing = Long.MIN_VALUE;
    }
}
