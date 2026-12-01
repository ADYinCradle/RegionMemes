package dev.regionalmemes.guangdong;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class KitchenUtensilBlock extends BaseEntityBlock {
    private static final VoxelShape BOWL = Shapes.or(box(4, 0, 4, 12, 2, 12), box(2, 2, 2, 14, 7, 14));
    private static final VoxelShape BOARD = Shapes.or(box(1, 0, 3, 13, 2, 13), box(13, 0, 6, 16, 2, 10));
    final CookingRecipe.Technique method;

    KitchenUtensilBlock(Properties properties, CookingRecipe.Technique method) {
        super(properties);
        this.method = method;
    }

    @Override
    public KitchenUtensilEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new KitchenUtensilEntity(pos, state);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return method == CookingRecipe.Technique.MIX ? BOWL : BOARD;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) {
            player.openMenu(getMenuProvider(state, level, pos));
        }
        return InteractionResult.SUCCESS;
    }

    @Override
    protected MenuProvider getMenuProvider(BlockState state, Level level, BlockPos pos) {
        return level.getBlockEntity(pos) instanceof KitchenUtensilEntity station ? station : null;
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (level.getBlockEntity(pos) instanceof KitchenUtensilEntity station) {
            station.finishWhenReady(level);
        }
    }
}
