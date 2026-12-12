package dev.beatjapgun.emplaced;

import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.common.util.BlockSnapshot;
import net.neoforged.neoforge.event.EventHooks;
import org.jspecify.annotations.Nullable;

public final class BattlePlacement {
    private static final int RADIUS = 4;

    private BattlePlacement() {}

    public static @Nullable BlockPos place(Mob soldier, UUID battle, Kind kind, ItemContainerContents kit) {
        var level = (ServerLevel) soldier.level();
        if (!EventHooks.canEntityGrief(level, soldier)) return null;
        var stacks = kit.itemCopies().toList();
        var equipment = stacks.getFirst();
        var reserve = stacks.subList(1, stacks.size());
        if (equipment.getCount() != 1 || reserve.stream().anyMatch(s -> !s.is(kind.ammo()) || s.getCount() > s.getMaxStackSize()))
            return null;
        var state = ((EmplacementItem) equipment.getItem()).getBlock().defaultBlockState()
                .setValue(HorizontalDirectionalBlock.FACING, soldier.getDirection());
        for (var pos : BlockPos.withinClippedManhattan(soldier.blockPosition(), RADIUS, 0, RADIUS)) {
            if (!clear(level, soldier, pos, state)) continue;
            var anchor = pos.immutable();
            var before = new ArrayList<BlockSnapshot>();
            var previous = level.capturedBlockSnapshots;
            boolean capturing = level.captureBlockSnapshots;
            level.capturedBlockSnapshots = before;
            level.captureBlockSnapshots = true;
            try {
                for (int i = 0; i < EmplacementPart.count(kind); i++) {
                    var block = i == 0 ? state : EmplacementPart.part(i);
                    if (!level.setBlock(EmplacementPart.cell(anchor, i), block, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE)) break;
                }
            } finally {
                level.captureBlockSnapshots = capturing;
                level.capturedBlockSnapshots = previous;
            }
            if (before.size() != EmplacementPart.count(kind) || denied(level, soldier, before)
                    || !soldier.isAlive() || level.getBlockState(anchor) != state
                    || !(level.getBlockEntity(anchor) instanceof EmplacementBlockEntity station)
                    || !station.intact()) {
                for (int i = before.size() - 1; i >= 0; i--) {
                    var cell = before.get(i);
                    if (cell.getCurrentState() == (i == 0 ? state : EmplacementPart.part(i)))
                        cell.restore(Block.UPDATE_SKIP_ALL_SIDEEFFECTS);
                }
                return null;
            }
            state.getBlock().setPlacedBy(level, anchor, state, soldier, equipment);
            BattleStock.bind(station, battle, soldier.getUUID(), ItemContainerContents.fromItems(reserve));
            for (var cell : before) {
                var at = cell.getPos();
                var placed = cell.getCurrentState();
                placed.onPlace(level, at, cell.getState(), false);
                level.markAndNotifyBlock(at, level.getChunkAt(at), cell.getState(), placed, cell.getFlags(), Block.UPDATE_LIMIT);
            }
            return anchor;
        }
        return null;
    }

    private static boolean denied(ServerLevel level, Mob soldier, List<BlockSnapshot> before) {
        // NeoForge reads the saved state, not the current world state, for non-player placements.
        var placed = before.stream().map(cell -> BlockSnapshot.create(level.dimension(), level, cell.getPos())).toList();
        return placed.size() == 1 ? EventHooks.onBlockPlace(soldier, placed.getFirst(), Direction.UP)
                : EventHooks.onMultiBlockPlace(soldier, placed, Direction.UP);
    }

    private static boolean clear(ServerLevel level, Mob soldier, BlockPos anchor, BlockState state) {
        // Include neighbors touched by block entity updates.
        for (int x = (anchor.getX() - 2) >> 4; x <= (anchor.getX() + 2) >> 4; x++)
            for (int z = (anchor.getZ() - 2) >> 4; z <= (anchor.getZ() + 2) >> 4; z++)
                if (level.getChunkSource().getChunkNow(x, z) == null) return false;
        return EmplacementItem.canPlace(level, anchor, state, true, pos ->
                level.mayInteract(soldier, pos) && soldier.mayInteract(level, pos) && !protectedSpawn(level, pos));
    }

    // ServerLevel.mayInteract only checks spawn protection for players.
    private static boolean protectedSpawn(ServerLevel level, BlockPos pos) {
        if (!(level.getServer() instanceof DedicatedServer server) || server.spawnProtectionRadius() <= 0
                || server.getPlayerList().getOps().isEmpty()) return false;
        var spawn = level.getRespawnData();
        return level.dimension().equals(spawn.dimension())
                && Math.max(Math.abs(pos.getX() - spawn.pos().getX()), Math.abs(pos.getZ() - spawn.pos().getZ()))
                <= server.spawnProtectionRadius();
    }
}
