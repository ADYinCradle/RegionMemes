package dev.regionalmemes.dumpling;

import dev.regionalmemes.DishServing;
import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.util.Prediction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jspecify.annotations.Nullable;

public final class TableDumplingBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = box(2, 0, 2, 14, 4, 14);

    public TableDumplingBlock(Properties properties) {
        super(properties);
    }

    @Override
    public TableDumplingBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new TableDumplingBlockEntity(pos, state);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        return canSupportCenter(level, pos.below(), Direction.UP);
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
            Direction direction, BlockPos neighborPos, BlockState neighborState, RandomSource random) {
        if (direction == Direction.DOWN && !state.canSurvive(level, pos)) {
            return Blocks.AIR.defaultBlockState();
        }
        return super.updateShape(state, level, ticks, pos, direction, neighborPos, neighborState, random);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
        super.setPlacedBy(level, pos, state, placer, stack);
        if (!level.isClientSide()) {
            level.sendBlockUpdated(pos, state, state, UPDATE_CLIENTS);
        }
    }

    @Override
    public ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state, boolean includeData, Player player) {
        ItemStack item = RegionalMemes.TABLE_DUMPLING_ITEM.toStack();
        ItemContainerContents filling = level.getBlockEntity(pos) instanceof TableDumplingBlockEntity dumpling
                ? dumpling.fillingContents()
                : ItemContainerContents.EMPTY;
        item.set(DataComponents.CONTAINER, filling);
        return item;
    }

    @Override
    protected InteractionResult useItemOn(ItemStack heldItem, BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hit) {
        return hand == InteractionHand.MAIN_HAND ? useWithoutItem(state, level, pos, player, hit) : InteractionResult.PASS;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!(level.getBlockEntity(pos) instanceof TableDumplingBlockEntity dumpling)) {
            return InteractionResult.PASS;
        }

        ItemStack filling = dumpling.getFilling();
        FoodProperties food = filling.get(DataComponents.FOOD);
        if (food == null || !player.canEat(true)) {
            return InteractionResult.PASS;
        }

        if (level.isClientSide()) {
            return InteractionResult.SUCCESS_SERVER;
        }
        if (!level.removeBlock(pos, false)) {
            return InteractionResult.PASS;
        }

        if (filling.has(DataComponents.CONSUMABLE)) {
            ItemStack remainder = filling.copy().finishUsingItem(level, player);
            if (!remainder.isEmpty() && !ItemStack.matches(remainder, filling)) {
                player.getInventory().placeItemBackInInventory(remainder, Prediction.SERVER_ONLY);
            }
        } else {
            player.getFoodData().eat(food);
        }
        // Use the plate ID for the dish bonus regardless of filling type or custom name.
        DishServing.TABLE_DUMPLING.serve(level, player, RegionalMemes.TABLE_DUMPLING_ITEM.toStack());
        return InteractionResult.SUCCESS_SERVER;
    }
}
