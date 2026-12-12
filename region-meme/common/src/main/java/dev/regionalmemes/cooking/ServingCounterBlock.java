package dev.regionalmemes.cooking;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.IntStream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.WorldlyContainerHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/** A hopper under the landing counter can collect from a pot whose bottom is occupied by a fire. */
public final class ServingCounterBlock extends Block implements WorldlyContainerHolder {
    ServingCounterBlock(Properties properties) { super(properties); }

    @Override
    public WorldlyContainer getContainer(BlockState state, LevelAccessor level, BlockPos pos) {
        var neighbors = new ArrayList<SidedFoodContainer>();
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
