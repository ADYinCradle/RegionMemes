package dev.beatjap.fortification;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentUtils;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.util.BlockSnapshot;
import net.neoforged.neoforge.event.EventHooks;
import org.jspecify.annotations.Nullable;

public final class SiteBlueprintItem extends Item {
    private final String site;

    public SiteBlueprintItem(Properties properties, String site) {
        super(properties);
        this.site = site;
    }

    SitePlan plan(Player player) {
        return SitePlan.get(site, player.getDirection());
    }

    record Problem(Component message, @Nullable BlockPos obstruction) {}

    static @Nullable Problem check(Player player, ItemStack blueprint, BlockPos origin, SitePlan plan) {
        var level = player.level();
        int radius = plan.size().getX() / 2;
        int height = plan.size().getY() - 1;
        var min = origin.offset(-radius, 0, -radius);
        var max = origin.offset(radius, height - 1, radius);
        if (!level.isInWorldBounds(min.below()) || !level.isInWorldBounds(max)) {
            return new Problem(Component.translatable("site.beatjap.bounds"), null);
        }
        // Include the immediate neighbors that will receive block updates.
        for (int x = (min.getX() - 1) >> 4; x <= (max.getX() + 1) >> 4; x++) {
            for (int z = (min.getZ() - 1) >> 4; z <= (max.getZ() + 1) >> 4; z++) {
                if (level.getChunkSource().getChunkNow(x, z) == null) {
                    return new Problem(Component.translatable("site.beatjap.unloaded"), null);
                }
            }
        }
        for (var offset : plan.supports()) {
            var ground = origin.offset(offset);
            var state = level.getBlockState(ground);
            if (state.hasBlockEntity() || !state.getFluidState().isEmpty() || !state.isFaceSturdy(level, ground, Direction.UP)) {
                return new Problem(Component.translatable("site.beatjap.floor"), ground);
            }
            // Include the walkways, doorway and reserved pad, not just the walls.
            for (int y = 1; y <= height; y++) {
                var pos = ground.above(y);
                if (!level.getBlockState(pos).isAir()) {
                    return new Problem(Component.translatable("site.beatjap.blocked"), pos);
                }
            }
        }
        var entities = level.getEntities(null, AABB.encapsulatingFullBlocks(min, max));
        for (var cell : plan.blocks()) {
            var pos = origin.offset(cell.offset());
            if (!level.getWorldBorder().isWithinBounds(pos) || !level.mayInteract(player, pos)
                    || !player.mayUseItemAt(pos, Direction.UP, blueprint)) {
                return new Problem(Component.translatable("site.beatjap.denied"), pos);
            }
            for (var entity : entities) {
                if (entity.getBoundingBox().intersects(pos)) {
                    return new Problem(Component.translatable("site.beatjap.occupied"), pos);
                }
            }
        }
        if (!player.hasInfiniteMaterials()) {
            var missing = new ArrayList<Component>();
            plan.materials().forEach((item, count) -> {
                int deficit = count - player.getInventory().countItem(item);
                if (deficit > 0) missing.add(Component.translatable(item.getDescriptionId()).append(" ×" + deficit));
            });
            if (!missing.isEmpty()) {
                return new Problem(Component.translatable("site.beatjap.missing",
                        ComponentUtils.formatList(missing, Component.literal("  "))), null);
            }
        }
        return null;
    }

    @Override
    public InteractionResult onItemUseFirst(ItemStack stack, UseOnContext context) {
        if (context.getClickedFace() != Direction.UP) return InteractionResult.PASS;
        if (context.getLevel().isClientSide()) return InteractionResult.SUCCESS;
        if (!(context.getPlayer() instanceof ServerPlayer player)) return InteractionResult.FAIL;
        var origin = context.getClickedPos().above();
        var plan = plan(player);
        var problem = check(player, stack, origin, plan);
        if (problem != null) {
            player.sendOverlayMessage(problem.message());
            return InteractionResult.FAIL;
        }
        if (!place(player, origin, plan)) {
            player.sendOverlayMessage(Component.translatable("site.beatjap.denied"));
            return InteractionResult.FAIL;
        }
        player.level().playSound(null, origin, SoundEvents.WOOD_PLACE, SoundSource.BLOCKS, 1.0F, 0.85F);
        player.sendOverlayMessage(Component.translatable("site.beatjap.built"));
        return InteractionResult.SUCCESS;
    }

    private static boolean place(ServerPlayer player, BlockPos origin, SitePlan plan) {
        var level = player.level();
        // Use-first runs outside NeoForge's ItemStack.useOn snapshot scope. Defer payment and
        // neighbor notifications until the entire multi-place event has been accepted.
        var snapshots = new ArrayList<BlockSnapshot>();
        var previous = level.capturedBlockSnapshots;
        level.capturedBlockSnapshots = snapshots;
        level.captureBlockSnapshots = true;
        try {
            for (var cell : plan.blocks()) {
                if (!level.setBlock(origin.offset(cell.offset()), cell.state(), Block.UPDATE_ALL)) break;
            }
        } finally {
            level.captureBlockSnapshots = false;
            level.capturedBlockSnapshots = previous;
        }
        if (snapshots.size() != plan.blocks().size() || EventHooks.onMultiBlockPlace(player, snapshots, Direction.UP)) {
            rollback(level, snapshots);
            return false;
        }
        if (!player.hasInfiniteMaterials()) {
            var inventory = player.getInventory();
            plan.materials().forEach((item, count) ->
                    ContainerHelper.clearOrCountMatchingItems(inventory, stack -> stack.getItem() == item, count, false));
            inventory.setChanged();
        }
        var crate = origin.offset(plan.crate());
        var state = level.getBlockState(crate);
        state.getBlock().setPlacedBy(level, crate, state, player, new ItemStack(state.getBlock()));
        for (var snapshot : snapshots) {
            var pos = snapshot.getPos();
            var placed = snapshot.getCurrentState();
            placed.onPlace(level, pos, snapshot.getState(), false);
            level.markAndNotifyBlock(pos, level.getChunkAt(pos), snapshot.getState(), placed, snapshot.getFlags(), Block.UPDATE_LIMIT);
        }
        return true;
    }

    private static void rollback(ServerLevel level, List<BlockSnapshot> snapshots) {
        level.restoringBlockSnapshots = true;
        try {
            for (var snapshot : snapshots.reversed()) snapshot.restore(Block.UPDATE_SKIP_ALL_SIDEEFFECTS);
        } finally {
            level.restoringBlockSnapshots = false;
        }
    }
}
