package dev.beatjapgun.power.ropeway;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.ropeway.RopewayLines.Line;
import dev.beatjapgun.power.ropeway.RopewayPackets.Forget;
import dev.beatjapgun.power.ropeway.RopewayPackets.Load;
import dev.beatjapgun.power.ropeway.RopewayPackets.Motion;
import dev.beatjapgun.power.ropeway.RopewayPackets.Page;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import it.unimi.dsi.fastutil.longs.LongSet;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.level.ChunkWatchEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import org.jspecify.annotations.Nullable;

/** Server thread only. The scheduler owns the line and its live cargo. */
@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class RopewaySync {
    private static final Map<ServerLevel, RopewaySync> LEVELS = new HashMap<>();
    private static long nextId;
    private final Map<BlockPos, Track> lines = new HashMap<>();
    private final Map<Long, Set<Track>> byChunk = new HashMap<>();

    public static void put(ServerLevel level, Line line, @Nullable RopewayCargo cargo) {
        var index = LEVELS.computeIfAbsent(level, key -> new RopewaySync());
        var start = line.nodes().getFirst();
        var track = new Track(line, cargo);
        var old = index.lines.put(start, track);
        if (old != null) index.drop(old);
        var source = level.getChunkSource();
        for (long key : track.chunks) {
            index.byChunk.computeIfAbsent(key, k -> new HashSet<>()).add(track);
            var pos = ChunkPos.unpack(key);
            if (source.getChunkNow(pos.x(), pos.z()) == null) continue;
            for (var player : source.chunkMap.getPlayers(pos, false)) track.watch(player, key);
        }
    }

    /** Call after the tick commits, including transitions into and out of suspension. */
    public static void step(ServerLevel level, Line line, boolean running) {
        LEVELS.get(level).lines.get(line.nodes().getFirst()).step(running);
    }

    public static void remove(ServerLevel level, BlockPos start) {
        var index = LEVELS.get(level);
        index.drop(index.lines.remove(start));
    }

    private void drop(Track track) {
        for (long key : track.chunks) {
            var tracks = byChunk.get(key);
            tracks.remove(track);
            if (tracks.isEmpty()) byChunk.remove(key);
        }
        var forget = new Forget(track.id);
        track.viewers.keySet().forEach(player -> PacketDistributor.sendToPlayer(player, forget));
    }

    @SubscribeEvent public static void sent(ChunkWatchEvent.Sent event) {
        var index = LEVELS.get(event.getLevel());
        if (index == null) return;
        long key = event.getPos().pack();
        for (var track : index.byChunk.getOrDefault(key, Set.of())) track.watch(event.getPlayer(), key);
    }

    @SubscribeEvent public static void unwatch(ChunkWatchEvent.UnWatch event) {
        var index = LEVELS.get(event.getLevel());
        if (index == null) return;
        long key = event.getPos().pack();
        for (var track : index.byChunk.getOrDefault(key, Set.of())) track.unwatch(event.getPlayer(), key);
    }

    @SubscribeEvent public static void leave(EntityLeaveLevelEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        var index = LEVELS.get(event.getLevel());
        if (index != null) for (var track : index.lines.values()) track.viewers.remove(player);
    }

    @SubscribeEvent public static void unload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) LEVELS.remove(level);
    }

    // Compare crossings in half-block units. A short diagonal can clip a chunk between two light samples.
    private static void cover(LongSet chunks, BlockPos a, BlockPos b) {
        int x = a.getX() >> 4, z = a.getZ() >> 4;
        int dx = b.getX() - a.getX(), dz = b.getZ() - a.getZ();
        int sx = Integer.signum(dx), sz = Integer.signum(dz);
        int nextX = (sx > 0 ? 31 - 2 * (a.getX() & 15) : 1 + 2 * (a.getX() & 15));
        int nextZ = (sz > 0 ? 31 - 2 * (a.getZ() & 15) : 1 + 2 * (a.getZ() & 15));
        chunks.add(ChunkPos.pack(x, z));
        while (x != b.getX() >> 4 || z != b.getZ() >> 4) {
            int order = nextX * Math.abs(dz) - nextZ * Math.abs(dx);
            if (order == 0) chunks.add(ChunkPos.pack(x + Math.max(sx, 0), z + Math.max(sz, 0)));
            if (order <= 0) { x += sx; nextX += 32; }
            if (order >= 0) { z += sz; nextZ += 32; }
            chunks.add(ChunkPos.pack(x, z));
        }
    }

    private static final class Track {
        private final long id = ++nextId;
        private final List<BlockPos> nodes;
        private final LongSet chunks = new LongOpenHashSet();
        private final Map<ServerPlayer, LongSet> viewers = new HashMap<>();
        private final List<RopewayCargo.Bucket> buckets;
        private final double end;
        private long tick, lastSync;
        private int size, headCount;
        private RopewayCargo.@Nullable Bucket tail;
        private boolean running, arrived, queued;

        Track(Line line, @Nullable RopewayCargo cargo) {
            nodes = line.nodes();
            for (int i = 1; i < nodes.size(); i++) cover(chunks, nodes.get(i - 1), nodes.get(i));
            end = line.path().length() / RopewayPackets.SPEED;
            buckets = cargo == null ? List.of() : cargo.buckets();
            size = buckets.size();
            headCount = size == 0 ? 0 : buckets.getFirst().count();
            tail = size == 0 ? null : buckets.getLast();
        }

        void watch(ServerPlayer player, long key) {
            if (!player.connection.hasChannel(Page.TYPE)) return;
            var seen = viewers.computeIfAbsent(player, p -> new LongOpenHashSet());
            if (!seen.add(key) || seen.size() > 1) return;

            int node = 0, load = 0;
            while (node < nodes.size() || load < size) {
                int n = node + Math.min(nodes.size() - node, RopewayPackets.NODES);
                int limit = load + Math.min(size - load, RopewayPackets.LOADS);
                var page = new ArrayList<Load>(limit - load);
                while (load < limit) {
                    var bucket = buckets.get(load++);
                    page.add(new Load(bucket.travelTicks(), RopewayPackets.display(bucket)));
                }
                PacketDistributor.sendToPlayer(player, new Page(player.level().dimension(), id,
                        n == nodes.size() && load == size, tick, running, nodes.subList(node, n), page));
                node = n;
            }
        }

        void unwatch(ServerPlayer player, long key) {
            var seen = viewers.get(player);
            if (seen != null && seen.remove(key) && seen.isEmpty()) {
                viewers.remove(player);
                PacketDistributor.sendToPlayer(player, new Forget(id));
            }
        }

        void step(boolean active) {
            if (active) tick++;
            int count = buckets.size();
            int head = count == 0 ? 0 : buckets.getFirst().count();
            boolean atEnd = count > 0 && buckets.getFirst().travelTicks() == end;
            var last = count == 0 ? null : buckets.getLast();
            boolean stopped = count > 0 && last.travelTicks() >= end - (count - 1) * RopewayPackets.GAP_TICKS;
            // At most one pop and one append. A tail already jammed at zero is not another dispatch.
            boolean launched = count > 0 && last != tail && last.travelTicks() == 0;
            boolean delivered = size + (launched ? 1 : 0) > count;
            boolean changed = delivered || launched || head != headCount || count > 0 &&
                    (active != running || atEnd != arrived || stopped != queued || active && !stopped && tick - lastSync >= 100);
            if (changed && !viewers.isEmpty()) {
                var motion = new Motion(id, tick, active, delivered, head,
                        launched ? RopewayPackets.display(last) : ItemStack.EMPTY);
                viewers.keySet().forEach(player -> PacketDistributor.sendToPlayer(player, motion));
                lastSync = tick;
            }
            size = count;
            headCount = head;
            tail = last;
            running = active;
            arrived = atEnd;
            queued = stopped;
        }
    }
}
