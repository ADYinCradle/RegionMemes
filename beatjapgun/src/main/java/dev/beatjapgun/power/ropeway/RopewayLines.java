package dev.beatjapgun.power.ropeway;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.BeatjapGun;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;
import org.jspecify.annotations.Nullable;

public final class RopewayLines extends SavedData {
    public record Line(List<BlockPos> nodes, boolean complete, RopewayPath path) {}

    private record SavedLine(List<BlockPos> nodes, boolean complete) {
        private static final Codec<SavedLine> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BlockPos.CODEC.listOf().fieldOf("nodes").forGetter(SavedLine::nodes),
                Codec.BOOL.fieldOf("complete").forGetter(SavedLine::complete)
        ).apply(instance, SavedLine::new));
    }

    public static final SavedDataType<RopewayLines> TYPE = new SavedDataType<>(
            Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_lines"), RopewayLines::new,
            SavedLine.CODEC.listOf().fieldOf("lines").xmap(RopewayLines::new, RopewayLines::saveLines).codec(), null);

    private final Map<BlockPos, Line> byNode = new HashMap<>();

    private RopewayLines() {}

    private RopewayLines(List<SavedLine> lines) {
        for (var line : lines) {
            if (line.nodes().stream().noneMatch(byNode::containsKey)) index(line.nodes(), line.complete());
        }
    }

    private List<SavedLine> saveLines() {
        return byNode.entrySet().stream().filter(e -> e.getKey().equals(e.getValue().nodes().getFirst()))
                .map(e -> new SavedLine(e.getValue().nodes(), e.getValue().complete())).toList();
    }

    public static RopewayLines get(ServerLevel level) { return level.getDataStorage().computeIfAbsent(TYPE); }

    public @Nullable Line at(BlockPos pos) { return byNode.get(pos); }

    private @Nullable Line index(List<BlockPos> nodes, boolean complete) {
        var path = RopewayPath.create(nodes);
        if (path.isEmpty()) return null;
        var line = new Line(List.copyOf(nodes), complete, path.get());
        for (var pos : nodes) byNode.put(pos, line);
        return line;
    }

    @Nullable Line extend(BlockPos start, @Nullable Line previous, BlockPos end, boolean station) {
        var nodes = new ArrayList<>(previous == null ? List.of(start) : previous.nodes());
        nodes.add(end.immutable());
        var line = index(nodes, station);
        if (line != null) setDirty();
        return line;
    }

    int disconnect(ServerLevel level, BlockPos pos) {
        var line = byNode.get(pos);
        if (line == null) return 0;
        for (var node : line.nodes()) byNode.remove(node);
        setDirty();
        int spans = line.nodes().size() - 1;
        var rope = new ItemStack(RopewayBlock.ROPE.get(), spans);
        while (!rope.isEmpty()) Block.popResource(level, pos, rope.split(rope.getMaxStackSize()));
        return spans;
    }
}
