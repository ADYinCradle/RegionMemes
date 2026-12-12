package dev.beatjapgun.emplaced;

import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.Shapes;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class EmplacementItem extends BlockItem {
    private EmplacementItem(Block block, Properties properties) {
        super(block, properties.useBlockDescriptionPrefix());
    }

    public static DeferredItem<EmplacementItem> register(DeferredRegister.Items items, DeferredBlock<?> block) {
        return items.registerItem(block.getId().getPath(), p -> new EmplacementItem(block.get(), p));
    }

    private static boolean groundTarget(BlockPlaceContext context) {
        return context.getClickedFace() == Direction.UP && EmplacementPart.loaded(context.getLevel(), context.getClickedPos());
    }

    @Override public InteractionResult place(BlockPlaceContext context) {
        return groundTarget(context) ? super.place(context) : InteractionResult.FAIL;
    }

    @Override protected boolean canPlace(BlockPlaceContext context, BlockState state) {
        var level = context.getLevel();
        var player = context.getPlayer();
        return canPlace(level, context.getClickedPos(), state, false, pos -> player == null
                || level.mayInteract(player, pos) && player.mayUseItemAt(pos, Direction.UP, context.getItemInHand()));
    }

    static boolean canPlace(Level level, BlockPos anchor, BlockState state, boolean requireEmpty, Predicate<BlockPos> allowed) {
        var kind = EmplacementConfig.Kind.of(state);
        for (int i = 0; i < EmplacementPart.count(kind); i++) {
            var pos = EmplacementPart.cell(anchor, i);
            if ((requireEmpty || i != 0) && (!EmplacementPart.loaded(level, pos) || !level.isEmptyBlock(pos))) return false;
            if (!level.getWorldBorder().isWithinBounds(pos) || !level.getFluidState(pos).isEmpty()
                    || !EmplacementPart.supported(level, pos) || !allowed.test(pos)) return false;
        }
        var corner = kind.size() == 3 ? anchor.north().west() : anchor;
        var area = new AABB(corner).expandTowards(kind.size() - 1, 0, kind.size() - 1);
        var footprint = Shapes.or(Shapes.create(area), state.getCollisionShape(level, anchor).move(anchor));
        var bounds = footprint.bounds();
        if (requireEmpty) {
            if (!level.getEntities((Entity) null, bounds, entity -> true).isEmpty()
                    || bounds.maxY > anchor.getY() + 1 && !level.isEmptyBlock(anchor.above())) return false;
        } else if (!level.isUnobstructed(null, footprint)) return false;
        return level.noBlockCollision(null, bounds);
    }

    @Override protected boolean placeBlock(BlockPlaceContext context, BlockState state) {
        if (!super.placeBlock(context, state)) return false;
        var level = context.getLevel();
        var anchor = context.getClickedPos();
        var kind = EmplacementConfig.Kind.of(state);
        for (int i = 1; i < EmplacementPart.count(kind); i++) {
            var pos = EmplacementPart.cell(anchor, i);
            if (!level.isEmptyBlock(pos) || !level.setBlock(pos, EmplacementPart.part(i), Block.UPDATE_ALL)) {
                level.removeBlock(anchor, false);
                return false;
            }
        }
        return true;
    }

    public boolean canDeploy(BlockPlaceContext context, BlockState state) {
        return groundTarget(context) && context.canPlace() && canPlace(context, state);
    }
}
