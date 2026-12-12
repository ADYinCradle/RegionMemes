package dev.beatjapgun.emplaced;

import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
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
        var level = context.getLevel();
        var pos = context.getClickedPos();
        return context.getClickedFace() == Direction.UP && level.isLoaded(pos)
                && level.getWorldBorder().isWithinBounds(pos) && level.getFluidState(pos).isEmpty();
    }

    @Override public InteractionResult place(BlockPlaceContext context) {
        return groundTarget(context) ? super.place(context) : InteractionResult.FAIL;
    }

    @Override protected boolean canPlace(BlockPlaceContext context, BlockState state) {
        var level = context.getLevel();
        var pos = context.getClickedPos();
        var footprint = Shapes.or(Shapes.block(), state.getCollisionShape(level, pos));
        return state.canSurvive(level, pos) && level.isUnobstructed(null, footprint.move(pos))
                && level.noBlockCollision(null, footprint.bounds().move(pos));
    }

    public boolean canDeploy(BlockPlaceContext context, BlockState state) {
        return groundTarget(context) && context.canPlace() && canPlace(context, state);
    }
}
