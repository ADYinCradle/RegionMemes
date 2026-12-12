package dev.beatjapgun.power.ropeway;

import dev.beatjapgun.power.ropeway.RopewayLines.Line;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.jspecify.annotations.Nullable;

public final class SteelRopeItem extends Item {
    private record Selection(ResourceKey<Level> dimension, BlockPos pos, @Nullable Line line) {}
    private final Map<Player, Selection> selections = new WeakHashMap<>();

    SteelRopeItem(Properties properties) { super(properties); }

    @Override public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (!player.isSecondaryUseActive()) return InteractionResult.PASS;
        if (level instanceof ServerLevel && selections.remove(player) != null) tell(player, "cancel");
        return InteractionResult.SUCCESS;
    }

    void connect(ServerLevel level, Player player, ItemStack stack, BlockPos pos, boolean station) {
        var lines = RopewayLines.get(level);
        var start = selections.remove(player);
        var current = lines.at(pos);
        if (start == null) {
            if (current == null && !station) {
                tell(player, "need_station");
                return;
            }
            if (current != null && (current.complete() || !current.nodes().getLast().equals(pos))) {
                tell(player, "occupied");
                return;
            }
            selections.put(player, new Selection(level.dimension(), pos.immutable(), current));
            tell(player, station ? "start" : "resume", RopewayPath.MAX_SEGMENT_LENGTH);
        } else if (start.dimension() != level.dimension()) {
            tell(player, "dimension");
        } else if (start.pos().equals(pos)) {
            tell(player, "cancel");
        } else if (current != null) {
            tell(player, "occupied");
        } else if (lines.at(start.pos()) != start.line() || !level.mayInteract(player, start.pos())
                || start.line() == null && !stationPresent(level, start.pos())) {
            tell(player, "changed");
        } else {
            var line = lines.extend(level, start.pos(), start.line(), pos, station);
            if (line == null) {
                tell(player, "too_far", RopewayPath.MAX_SEGMENT_LENGTH);
                return;
            }
            stack.shrink(1);
            tell(player, station ? "complete" : "tower", line.nodes().size() - 1);
        }
    }

    private static boolean stationPresent(ServerLevel level, BlockPos pos) {
        var chunk = level.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4);
        return chunk != null && chunk.getBlockState(pos).is(RopewayBlock.STATION.get());
    }

    private static void tell(Player player, String key, Object... args) {
        player.sendOverlayMessage(Component.translatable("ropeway.beatjapgun." + key, args));
    }
}
