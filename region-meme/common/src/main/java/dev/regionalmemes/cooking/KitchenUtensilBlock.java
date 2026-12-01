package dev.regionalmemes.cooking;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.redstone.Orientation;
import org.jspecify.annotations.Nullable;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Prediction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public class KitchenUtensilBlock extends BaseEntityBlock {
    static final VoxelShape BOWL = Shapes.or(box(4, 0, 4, 12, 2, 12), box(2, 2, 2, 14, 7, 14));
    static final VoxelShape BOARD = Shapes.or(box(1, 0, 3, 13, 2, 13), box(13, 0, 6, 16, 2, 10));
    static final VoxelShape WOK = Shapes.or(box(2, 0, 3, 14, 5, 15), box(7, 4, 0, 9, 6, 5));
    final CookingRecipe.Technique method;
    private final VoxelShape shape;

    protected KitchenUtensilBlock(Properties properties, CookingRecipe.Technique method, VoxelShape shape) {
        super(properties);
        this.method = method;
        this.shape = shape;
    }

    @Override
    public KitchenUtensilEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new KitchenUtensilEntity(pos, state);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) { return shape; }

    protected boolean acceptsHandLoading() { return false; }

    @Override
    protected InteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        if (!acceptsHandLoading() || player.isSecondaryUseActive()) return InteractionResult.TRY_WITH_EMPTY_HAND;
        if (level instanceof ServerLevel server && level.getBlockEntity(pos) instanceof KitchenUtensilEntity station) {
            var ready = station.items.getItem(CookingMenu.RESULT_SLOT);
            if (!ready.isEmpty()) {
                player.getInventory().placeItemBackInInventory(station.items.removeItem(CookingMenu.RESULT_SLOT, ready.getCount()), Prediction.SERVER_ONLY);
                return InteractionResult.SUCCESS_SERVER;
            }
            if (!held.isEmpty() && station.startFromHand(server, player, held)) return InteractionResult.SUCCESS_SERVER;
        }
        return InteractionResult.TRY_WITH_EMPTY_HAND;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) player.openMenu(getMenuProvider(state, level, pos));
        return InteractionResult.SUCCESS;
    }

    @Override
    protected MenuProvider getMenuProvider(BlockState state, Level level, BlockPos pos) {
        return level.getBlockEntity(pos) instanceof KitchenUtensilEntity station ? station : null;
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighbor, @Nullable Orientation orientation, boolean piston) {
        if (level instanceof ServerLevel server && server.getBlockEntity(pos) instanceof KitchenUtensilEntity station) station.powerChanged(server);
    }

    @Override protected boolean hasAnalogOutputSignal(BlockState state) { return true; }

    @Override
    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction side) {
        return level.getBlockEntity(pos) instanceof KitchenUtensilEntity station && station.outputReady() ? 15 : 0;
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (level.getBlockEntity(pos) instanceof KitchenUtensilEntity station) station.finishWhenReady(level);
    }
}
