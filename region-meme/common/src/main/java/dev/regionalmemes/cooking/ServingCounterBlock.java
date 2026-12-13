package dev.regionalmemes.cooking;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.IntStream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.WorldlyContainerHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.ScheduledTickAccess;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CrossCollisionBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.BlockHitResult;

/** Joined cabinets provide kitchen access. Hoppers still only reach local outlets. */
public final class ServingCounterBlock extends Block implements WorldlyContainerHolder {
    ServingCounterBlock(Properties properties) {
        super(properties);
        var state = stateDefinition.any();
        for (var key : CrossCollisionBlock.PROPERTY_BY_DIRECTION.values()) state = state.setValue(key, false);
        registerDefaultState(state);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        for (var key : CrossCollisionBlock.PROPERTY_BY_DIRECTION.values()) builder.add(key);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        var state = defaultBlockState();
        for (var side : Direction.Plane.HORIZONTAL) {
            var neighbor = context.getClickedPos().relative(side);
            state = state.setValue(CrossCollisionBlock.PROPERTY_BY_DIRECTION.get(side), context.getLevel().getBlockState(neighbor).is(this));
        }
        return state;
    }

    @Override
    protected BlockState updateShape(BlockState state, LevelReader level, ScheduledTickAccess ticks, BlockPos pos,
            Direction side, BlockPos neighborPos, BlockState neighbor, RandomSource random) {
        var key = CrossCollisionBlock.PROPERTY_BY_DIRECTION.get(side);
        return key == null ? state : state.setValue(key, neighbor.is(this));
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        var result = state;
        var sides = CrossCollisionBlock.PROPERTY_BY_DIRECTION;
        for (var side : Direction.Plane.HORIZONTAL)
            result = result.setValue(sides.get(rotation.rotate(side)), state.getValue(sides.get(side)));
        return result;
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        var result = state;
        var sides = CrossCollisionBlock.PROPERTY_BY_DIRECTION;
        for (var side : Direction.Plane.HORIZONTAL)
            result = result.setValue(sides.get(mirror.mirror(side)), state.getValue(sides.get(side)));
        return result;
    }

    @Override
    protected InteractionResult useItemOn(ItemStack held, BlockState state, Level level, BlockPos pos, Player player,
            InteractionHand hand, BlockHitResult hit) {
        // Placing the next cabinet or utensil must work without sneaking.
        return held.getItem() instanceof BlockItem ? InteractionResult.PASS : InteractionResult.TRY_WITH_EMPTY_HAND;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide()) {
            var menu = getMenuProvider(state, level, pos);
            if (menu == null) player.sendOverlayMessage(Component.translatable("gui.regional_memes.cooking.empty_counter"));
            else player.openMenu(menu);
        }
        return InteractionResult.SUCCESS;
    }

    @Override
    protected MenuProvider getMenuProvider(BlockState state, Level level, BlockPos pos) {
        return level.isClientSide() ? null : CookingMenu.atCounter(level, pos);
    }

    @Override
    public WorldlyContainer getContainer(BlockState state, LevelAccessor level, BlockPos pos) {
        var neighbors = new ArrayList<SidedFoodContainer>();
        if (level.getBlockEntity(pos.above()) instanceof SidedFoodContainer upper) neighbors.add(upper);
        for (var side : Direction.Plane.HORIZONTAL) {
            var next = pos.relative(side);
            if (level.hasChunkAt(next) && level.getBlockEntity(next) instanceof SidedFoodContainer source) neighbors.add(source);
        }
        return new Outlet(neighbors);
    }

    private record Outlet(List<SidedFoodContainer> neighbors) implements WorldlyContainer {
        private SidedFoodContainer source(int slot) { return neighbors.get(slot / 2); }
        private int outputSlot(int slot) { return CookingMenu.RESULT_SLOT + slot % 2; }
        @Override public int getContainerSize() { return neighbors.size() * 2; }
        @Override public boolean isEmpty() { return neighbors.stream().allMatch(n -> n.getItem(2).isEmpty() && n.getItem(3).isEmpty()); }
        @Override public ItemStack getItem(int slot) { return source(slot).getItem(outputSlot(slot)); }
        @Override public ItemStack removeItem(int slot, int count) { return source(slot).removeItem(outputSlot(slot), count); }
        @Override public ItemStack removeItemNoUpdate(int slot) { return source(slot).removeItemNoUpdate(outputSlot(slot)); }
        @Override public void setItem(int slot, ItemStack value) { source(slot).setItem(outputSlot(slot), value); }
        @Override public void setChanged() { neighbors.forEach(SidedFoodContainer::setChanged); }
        @Override public boolean stillValid(Player player) { return true; }
        @Override public void clearContent() {
            for (int i = 0; i < getContainerSize(); i++) setItem(i, ItemStack.EMPTY);
        }
        @Override public int[] getSlotsForFace(Direction side) {
            return side == Direction.DOWN ? IntStream.range(0, getContainerSize()).toArray() : new int[0];
        }
        @Override public boolean canPlaceItem(int slot, ItemStack stack) { return false; }
        @Override public boolean canPlaceItemThroughFace(int slot, ItemStack stack, Direction side) { return false; }
        @Override public boolean canTakeItemThroughFace(int slot, ItemStack stack, Direction side) { return side == Direction.DOWN; }
    }
}
