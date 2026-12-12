package dev.beatjapgun.power;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.generator.GeneratorBlockEntity;
import dev.beatjapgun.power.io.BeltLines;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.SectionPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.transfer.energy.EnergyHandlerUtil;
import net.neoforged.neoforge.transfer.transaction.Transaction;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class PowerGrid extends SavedData {
    public static final int TRANSFER_LIMIT = 512, MAX_WIRE_LENGTH = 16;

    enum NodeKind implements StringRepresentable {
        CABLE("cable"), POST("post"), MACHINE("machine");

        private final String name;
        NodeKind(String name) { this.name = name; }
        @Override public String getSerializedName() { return name; }
    }

    private record Node(BlockPos pos, NodeKind kind) {
        private static final Codec<Node> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(Node::pos),
                StringRepresentable.fromEnum(NodeKind::values).fieldOf("kind").forGetter(Node::kind)
        ).apply(instance, Node::new));
    }

    private record Edge(BlockPos first, BlockPos second) {
        private static final Codec<Edge> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BlockPos.CODEC.fieldOf("first").forGetter(Edge::first),
                BlockPos.CODEC.fieldOf("second").forGetter(Edge::second)
        ).apply(instance, Edge::of));

        private static Edge of(BlockPos a, BlockPos b) {
            return a.compareTo(b) < 0 ? new Edge(a.immutable(), b.immutable()) : new Edge(b.immutable(), a.immutable());
        }

        private BlockPos other(BlockPos pos) { return first.equals(pos) ? second : first; }
    }

    private static final Codec<PowerGrid> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Node.CODEC.listOf().fieldOf("nodes").forGetter(grid -> grid.nodes.entrySet().stream()
                    .map(entry -> new Node(entry.getKey(), entry.getValue())).toList()),
            Edge.CODEC.listOf().fieldOf("wires").forGetter(grid -> List.copyOf(grid.wires))
    ).apply(instance, PowerGrid::new));
    private static final SavedDataType<PowerGrid> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "power_grid"), PowerGrid::new, CODEC, null);
    private static final Direction[] SIDES = Direction.values();

    private final Map<BlockPos, NodeKind> nodes = new HashMap<>();
    private final Map<ChunkPos, Set<BlockPos>> chunkNodes = new HashMap<>();
    private final Set<Edge> wires = new HashSet<>();
    private final Map<BlockPos, TreeSet<BlockPos>> wireNeighbors = new HashMap<>();
    private final Set<BlockPos> poweredPosts = new HashSet<>();

    private final Map<BlockPos, List<Edge>> graph = new HashMap<>();
    private final Map<BlockPos, Map<BlockPos, Edge>> routes = new HashMap<>();
    private final List<List<BlockPos>> networks = new ArrayList<>();
    private final BeltLines belts = new BeltLines();
    private boolean topologyDirty = true;

    private PowerGrid() {}

    private PowerGrid(List<Node> nodes, List<Edge> wires) {
        for (var node : nodes) putNode(node.pos(), node.kind());
        for (var wire : wires) {
            if (withinWireRange(wire.first(), wire.second())
                    && this.nodes.get(wire.first()) == NodeKind.POST && this.nodes.get(wire.second()) == NodeKind.POST) {
                addWire(wire);
            }
        }
        setDirty(false);
    }

    static PowerGrid get(ServerLevel level) { return level.getDataStorage().computeIfAbsent(TYPE); }

    public static BeltLines belts(ServerLevel level) { return get(level).belts; }

    static boolean isLoaded(ServerLevel level, BlockPos pos) {
        return level.isLoaded(pos) && level.getChunkSource().getChunkNow(
                SectionPos.blockToSectionCoord(pos.getX()), SectionPos.blockToSectionCoord(pos.getZ())) != null;
    }

    void putNode(BlockPos pos, NodeKind kind) {
        if (nodes.get(pos) == kind) return;
        var key = pos.immutable();
        nodes.put(key, kind);
        chunkNodes.computeIfAbsent(ChunkPos.containing(key), ignored -> new HashSet<>()).add(key);
        topologyChanged();
    }

    void removeNode(BlockPos pos, NodeKind kind) {
        if (!nodes.remove(pos, kind)) return;
        var chunk = ChunkPos.containing(pos);
        var inChunk = chunkNodes.get(chunk);
        inChunk.remove(pos);
        if (inChunk.isEmpty()) chunkNodes.remove(chunk);
        topologyChanged();
    }

    private void topologyChanged() {
        topologyDirty = true;
        belts.invalidate();
        clearRoutes();
        setDirty();
    }

    private void clearRoutes() {
        routes.clear();
        belts.clearRoutes();
    }

    static NodeKind kindOf(Block block) {
        if (block instanceof PowerCableBlock) return NodeKind.CABLE;
        if (block instanceof WirePostBlock) return NodeKind.POST;
        return block instanceof PoweredMachineBlock ? NodeKind.MACHINE : null;
    }

    public static List<BlockPos> wireLinks(ServerLevel level, BlockPos pos) {
        var linked = get(level).wireNeighbors.get(pos);
        return linked == null ? List.of() : List.copyOf(linked);
    }

    private static boolean withinWireRange(BlockPos first, BlockPos second) {
        return !first.equals(second) && first.distSqr(second) <= MAX_WIRE_LENGTH * MAX_WIRE_LENGTH;
    }

    /** Adds a validated aerial link. Item payment is handled by the caller. */
    public static boolean connectWire(ServerLevel level, BlockPos first, BlockPos second) {
        if (!withinWireRange(first, second) || !WirePostBlock.canConnect(level, first)
                || !WirePostBlock.canConnect(level, second)) return false;
        var grid = get(level);
        var edge = Edge.of(first, second);
        if (!grid.addWire(edge)) return false;
        syncPost(level, first);
        syncPost(level, second);
        return true;
    }

    private boolean addWire(Edge edge) {
        if (!wires.add(edge)) return false;
        wireNeighbors.computeIfAbsent(edge.first(), ignored -> new TreeSet<>()).add(edge.second());
        wireNeighbors.computeIfAbsent(edge.second(), ignored -> new TreeSet<>()).add(edge.first());
        topologyChanged();
        return true;
    }

    /** Removes a link and drops its coil at a loaded endpoint, preferring the first position. */
    public static boolean disconnectWire(ServerLevel level, BlockPos first, BlockPos second) {
        BlockPos dropAt = isLoaded(level, first) ? first : isLoaded(level, second) ? second : null;
        if (dropAt == null) return false;
        var grid = get(level);
        if (!grid.wires.remove(Edge.of(first, second))) return false;
        grid.removeWireNeighbor(first, second);
        grid.removeWireNeighbor(second, first);
        grid.topologyChanged();
        syncPost(level, first);
        syncPost(level, second);
        Block.popResource(level, dropAt, WirePostBlock.coilStack());
        return true;
    }

    public static int disconnectWires(ServerLevel level, BlockPos pos) {
        int count = 0;
        for (var other : wireLinks(level, pos)) {
            if (disconnectWire(level, pos, other)) count++;
        }
        return count;
    }

    private void removeWireNeighbor(BlockPos pos, BlockPos other) {
        var linked = wireNeighbors.get(pos);
        linked.remove(other);
        if (linked.isEmpty()) wireNeighbors.remove(pos);
    }

    private static void syncPost(ServerLevel level, BlockPos pos) {
        if (isLoaded(level, pos)) level.getChunkSource().blockChanged(pos);
    }

    void postPowerChanged(ServerLevel level, BlockPos pos, boolean powered) {
        if (powered ? poweredPosts.add(pos.immutable()) : poweredPosts.remove(pos)) clearRoutes();
        if (powered) disconnectWires(level, pos);
    }

    void removePost(ServerLevel level, BlockPos pos) {
        disconnectWires(level, pos);
        poweredPosts.remove(pos);
        removeNode(pos, NodeKind.POST);
    }

    @SubscribeEvent public static void chunkLoaded(ChunkEvent.Load event) {
        if (event.getLevel() instanceof ServerLevel level) chunkAvailabilityChanged(level, event.getChunk().getPos());
    }

    @SubscribeEvent public static void chunkUnloaded(ChunkEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) chunkAvailabilityChanged(level, event.getChunk().getPos());
    }

    private static void chunkAvailabilityChanged(ServerLevel level, ChunkPos chunk) {
        var grid = level.getDataStorage().get(TYPE);
        if (grid != null && grid.chunkNodes.containsKey(chunk)) grid.clearRoutes();
    }

    @SubscribeEvent public static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var grid = level.getDataStorage().get(TYPE);
        if (grid != null) grid.distribute(level);
    }

    private void rebuildTopology() {
        graph.clear();
        networks.clear();
        for (var node : nodes.entrySet()) {
            var pos = node.getKey();
            var kind = node.getValue();
            var neighbors = new TreeSet<BlockPos>();
            for (var side : SIDES) {
                var other = pos.relative(side);
                var otherKind = nodes.get(other);
                if (otherKind == null || (kind == NodeKind.POST && otherKind == NodeKind.POST)) continue;
                if (side.getAxis().isHorizontal() || (kind != NodeKind.CABLE && otherKind != NodeKind.CABLE)) {
                    neighbors.add(other);
                }
            }
            var aerial = wireNeighbors.get(pos);
            if (aerial != null) neighbors.addAll(aerial);
            graph.put(pos, neighbors.stream().map(other -> Edge.of(pos, other)).toList());
        }

        var visited = new HashSet<BlockPos>();
        var pending = new ArrayDeque<BlockPos>();
        for (var start : nodes.keySet()) {
            if (!visited.add(start)) continue;
            var machines = new TreeSet<BlockPos>();
            pending.add(start);
            while (!pending.isEmpty()) {
                var pos = pending.removeFirst();
                if (nodes.get(pos) == NodeKind.MACHINE) machines.add(pos);
                for (var edge : graph.get(pos)) {
                    var other = edge.other(pos);
                    if (visited.add(other)) pending.addLast(other);
                }
            }
            if (!machines.isEmpty()) networks.add(List.copyOf(machines));
        }
        topologyDirty = false;
    }

    private Map<BlockPos, Edge> findRoutes(ServerLevel level, BlockPos start) {
        // Chunk events, redstone changes and edits invalidate these paths.
        var previous = new HashMap<BlockPos, Edge>();
        var pending = new ArrayDeque<BlockPos>();
        previous.put(start, null);
        pending.add(start);
        while (!pending.isEmpty()) {
            var pos = pending.removeFirst();
            for (var edge : graph.get(pos)) {
                var other = edge.other(pos);
                if (previous.containsKey(other) || poweredPosts.contains(other) || !isLoaded(level, other)) continue;
                // Check saved nodes against the world once when building the route.
                if (nodes.get(other) != kindOf(level.getBlockState(other).getBlock())) continue;
                previous.put(other, edge);
                pending.addLast(other);
            }
        }
        return previous;
    }

    static IndustryMetrics metrics(ServerLevel level, int workers) {
        var grid = level.getDataStorage().get(TYPE);
        if (grid == null) return new IndustryMetrics(0, 0, 0, workers);
        long generation = 0, stored = 0;
        var intact = new HashSet<BlockPos>();
        for (var node : grid.nodes.entrySet()) {
            var pos = node.getKey();
            if (node.getValue() != NodeKind.MACHINE || !isLoaded(level, pos)
                    || !(level.getBlockEntity(pos) instanceof PoweredMachineBlockEntity machine)) continue;
            stored += machine.energyStorage().getAmountAsLong();
            if (machine.isDamaged()) continue;
            intact.add(pos);
            if (machine instanceof GeneratorBlockEntity generator) generation += generator.generated();
        }
        return new IndustryMetrics(generation, grid.countConnected(level, intact), stored, workers);
    }

    private int countConnected(ServerLevel level, Set<BlockPos> remaining) {
        if (topologyDirty) rebuildTopology();
        int connected = 0;
        for (var network : networks) {
            if (network.size() == 1) continue;
            // A saved network may be split by unloaded chunks. Visit each live component once.
            for (var start : network) {
                if (!remaining.contains(start)) continue;
                var path = routes.computeIfAbsent(start, pos -> findRoutes(level, pos));
                int size = 0;
                for (var pos : path.keySet()) if (remaining.remove(pos)) size++;
                if (size > 1) connected += size;
            }
        }
        return connected;
    }

    private void distribute(ServerLevel level) {
        if (topologyDirty) rebuildTopology();
        belts.prepare(level, (pos, side) -> {
            var kind = nodes.get(pos);
            return kind != null && (kind != NodeKind.CABLE || side.getAxis().isHorizontal());
        });
        for (var network : networks) {
            if (network.size() == 1 && !belts.hasContacts()) continue;
            var sources = new ArrayList<PoweredMachineBlockEntity>();
            var consumers = new ArrayList<PoweredMachineBlockEntity>();
            var batteries = new ArrayList<PoweredMachineBlockEntity>();
            for (var pos : network) {
                if (!isLoaded(level, pos) || !(level.getBlockEntity(pos) instanceof PoweredMachineBlockEntity machine)
                        || machine.isDamaged()) continue;
                switch (machine.energyRole()) {
                    case SOURCE -> sources.add(machine);
                    case CONSUMER -> consumers.add(machine);
                    case STORAGE -> batteries.add(machine);
                }
            }
            rotate(sources, level.getGameTime());
            rotate(consumers, level.getGameTime());
            rotate(batteries, level.getGameTime());
            var budget = new TransferBudget(level);
            budget.distribute(sources, consumers);
            budget.distribute(batteries, consumers);
            if (belts.hasContacts()) {
                budget.supplyBelts(sources);
                budget.supplyBelts(batteries);
            }
            budget.distribute(sources, batteries);
            for (var source : batteries) {
                for (var target : batteries) {
                    int difference = source.energyStorage().getAmountAsInt() - target.energyStorage().getAmountAsInt();
                    if (difference > 1) budget.move(source, target, difference / 2);
                }
            }
        }
        belts.tick(level);
    }

    private static void rotate(List<?> machines, long tick) {
        if (machines.size() > 1) Collections.rotate(machines, -Math.floorMod(tick, machines.size()));
    }

    private final class TransferBudget {
        private final ServerLevel level;
        private final Map<Edge, Integer> edgeUse = new HashMap<>();
        private final Map<BlockPos, Integer> cableUse = new HashMap<>();

        private TransferBudget(ServerLevel level) { this.level = level; }

        private void distribute(List<PoweredMachineBlockEntity> sources, List<PoweredMachineBlockEntity> targets) {
            for (var target : targets) {
                for (var source : sources) move(source, target, TRANSFER_LIMIT);
            }
        }

        private void move(PoweredMachineBlockEntity source, PoweredMachineBlockEntity target, int limit) {
            var from = source.energyStorage();
            var to = target.energyStorage();
            if (topologyDirty || from.getAmountAsLong() == 0 || EnergyHandlerUtil.isFull(to)) return;
            var start = source.getBlockPos();
            var end = target.getBlockPos();
            var path = routes.computeIfAbsent(start, pos -> findRoutes(level, pos));
            if (!path.containsKey(end)) return;
            int available = Math.min(limit, remaining(path, start, end));
            if (available == 0) return;
            int sent = EnergyHandlerUtil.move(from, to, available, null);
            if (sent > 0) recordUse(path, start, end, sent);
        }

        private void supplyBelts(List<PoweredMachineBlockEntity> sources) {
            int cost = belts.cost();
            for (var source : sources) {
                var from = source.energyStorage();
                if (topologyDirty || from.getAmountAsLong() < cost) continue;
                var start = source.getBlockPos();
                var path = routes.computeIfAbsent(start, pos -> findRoutes(level, pos));
                for (var feed : belts.feeds(start, path.keySet())) {
                    if (!feed.line().needsPower() || remaining(path, start, feed.contact()) < cost) continue;
                    try (var transaction = Transaction.openRoot()) {
                        if (from.extract(cost, transaction) != cost) break;
                        transaction.commit();
                    }
                    recordUse(path, start, feed.contact(), cost);
                    feed.line().supplied();
                }
            }
        }

        private int remaining(Map<BlockPos, Edge> path, BlockPos start, BlockPos end) {
            int available = TRANSFER_LIMIT;
            for (var pos = end; !pos.equals(start); ) {
                var edge = path.get(pos);
                available = Math.min(available, TRANSFER_LIMIT - edgeUse.getOrDefault(edge, 0));
                available = Math.min(available, TRANSFER_LIMIT - cableUse.getOrDefault(pos, 0));
                if (available == 0) break;
                pos = edge.other(pos);
            }
            return available;
        }

        private void recordUse(Map<BlockPos, Edge> path, BlockPos start, BlockPos end, int sent) {
            for (var pos = end; !pos.equals(start); ) {
                var edge = path.get(pos);
                edgeUse.merge(edge, sent, Integer::sum);
                if (nodes.get(pos) == NodeKind.CABLE) cableUse.merge(pos, sent, Integer::sum);
                pos = edge.other(pos);
            }
        }
    }
}
