package dev.beatjapgun.power.ropeway;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.RopewayPorts;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class RopewayLines extends SavedData {
    private static final Logger LOGGER = LoggerFactory.getLogger(RopewayLines.class);

    public record Line(List<BlockPos> nodes, boolean complete, RopewayPath path) {}

    private record SavedLine(List<BlockPos> nodes, boolean complete) {
        private static final MapCodec<SavedLine> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                BlockPos.CODEC.listOf().fieldOf("nodes").forGetter(SavedLine::nodes),
                Codec.BOOL.fieldOf("complete").forGetter(SavedLine::complete)
        ).apply(instance, SavedLine::new));

        private Optional<Line> build() {
            return RopewayPath.create(nodes).map(path -> new Line(List.copyOf(nodes), complete, path));
        }
    }

    private static final class Route {
        private static final Codec<Route> CODEC = SavedLine.CODEC.<Line>flatXmap(
                saved -> saved.build().map(DataResult::success)
                        .orElseGet(() -> DataResult.error(() -> "Invalid ropeway path " + saved.nodes)),
                line -> DataResult.success(new SavedLine(line.nodes, line.complete))
        ).dispatch(route -> route.line, Route::contents);

        final Line line;
        final @Nullable RopewayCargo cargo;
        private @Nullable Direction startFacing, endFacing;
        private @Nullable RopewayPorts ports;

        Route(Line line, @Nullable RopewayCargo cargo) {
            this.line = line;
            this.cargo = cargo;
        }

        private static MapCodec<Route> contents(Line line) {
            var codec = RopewayCargo.codec(line.path);
            // Decode each cargo with its own path and the original registry context. Reject partial stacks.
            return MapCodec.of(codec.optionalFieldOf("cargo").comap(route -> Optional.ofNullable(route.cargo)),
                    Codec.PASSTHROUGH.optionalFieldOf("cargo").map(raw -> {
                        if (!line.complete) {
                            if (raw.isPresent()) LOGGER.warn("Ignoring cargo on unfinished ropeway at {}", line.nodes.getFirst());
                            return new Route(line, null);
                        }
                        var cargo = raw.flatMap(tag -> tag.read(codec).ifError(error ->
                                LOGGER.warn("Ignoring invalid ropeway cargo at {}: {}", line.nodes.getFirst(), error.message()))
                                .result());
                        return new Route(line, cargo.orElseGet(() -> new RopewayCargo(line.path)));
                    }));
        }

        private @Nullable RopewayPorts ports(ServerLevel level) {
            var start = line.nodes.getFirst();
            var end = line.nodes.getLast();
            var from = facing(level, start);
            if (from == null) return null;
            var to = facing(level, end);
            if (to == null) return null;
            if (from != startFacing || to != endFacing) {
                startFacing = from;
                endFacing = to;
                ports = new RopewayPorts(level, start, from, end, to);
            }
            return ports;
        }

        private static @Nullable Direction facing(ServerLevel level, BlockPos pos) {
            if (!level.shouldTickBlocksAt(ChunkPos.pack(pos))) return null;
            var chunk = level.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4);
            if (chunk == null) return null;
            var state = chunk.getBlockState(pos);
            return state.is(RopewayBlock.STATION.get()) ? state.getValue(RopewayBlock.FACING) : null;
        }
    }

    public static final SavedDataType<RopewayLines> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_lines"), RopewayLines::new,
            Route.CODEC.listOf().promotePartial(error -> LOGGER.warn("Invalid ropeway data: {}", error))
                    .fieldOf("lines").xmap(RopewayLines::new, lines -> List.copyOf(lines.byStart.values())).codec(), null);

    private final Map<BlockPos, Route> byStart = new LinkedHashMap<>();
    private final Map<BlockPos, Line> byNode = new HashMap<>();

    private boolean registered;

    private RopewayLines() {}

    private RopewayLines(List<Route> routes) {
        for (var route : routes) {
            if (route.line.nodes.stream().noneMatch(byNode::containsKey)) index(route);
            else LOGGER.warn("Skipping overlapping ropeway at {}", route.line.nodes.getFirst());
        }
    }

    @SubscribeEvent public static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var lines = level.getDataStorage().get(TYPE);
        if (lines == null) return;
        lines.register(level);
        boolean active = level.tickRateManager().runsNormally();
        for (var route : lines.byStart.values()) {
            if (route.cargo == null) continue;
            var ports = active ? route.ports(level) : null;
            if (ports != null && route.cargo.tick(ports, null)) lines.setDirty();
            RopewaySync.step(level, route.line, ports != null);
        }
    }

    public static RopewayLines get(ServerLevel level) {
        var lines = level.getDataStorage().computeIfAbsent(TYPE);
        lines.register(level);
        return lines;
    }

    // A player may edit a restored line before this dimension's first tick.
    private void register(ServerLevel level) {
        if (registered) return;
        for (var route : byStart.values()) RopewaySync.put(level, route.line, route.cargo);
        registered = true;
    }

    public @Nullable Line at(BlockPos pos) { return byNode.get(pos); }

    private void index(Route route) {
        byStart.put(route.line.nodes.getFirst(), route);
        for (var pos : route.line.nodes) byNode.put(pos, route.line);
    }

    @Nullable Line extend(ServerLevel level, BlockPos start, @Nullable Line previous, BlockPos end, boolean station) {
        var nodes = new ArrayList<>(previous == null ? List.of(start) : previous.nodes());
        nodes.add(end.immutable());
        var line = new SavedLine(nodes, station).build().orElse(null);
        if (line == null) return null;
        var route = new Route(line, station ? new RopewayCargo(line.path) : null);
        index(route);
        RopewaySync.put(level, line, route.cargo);
        setDirty();
        return line;
    }

    int disconnect(ServerLevel level, BlockPos pos) {
        var line = byNode.get(pos);
        if (line == null) return 0;
        var start = line.nodes.getFirst();
        var route = byStart.remove(start);
        for (var node : line.nodes()) byNode.remove(node);
        RopewaySync.remove(level, start);
        setDirty();
        int spans = line.nodes().size() - 1;
        var rope = new ItemStack(RopewayBlock.ROPE.get(), spans);
        while (!rope.isEmpty()) Block.popResource(level, pos, rope.split(rope.getMaxStackSize()));
        if (route.cargo != null) for (var stack : route.cargo.drain()) Block.popResource(level, pos, stack);
        return spans;
    }
}
