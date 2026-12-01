package dev.regionalmemes.cooking;

import net.minecraft.core.Direction;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntity;

/** Exposes the same physical slots to a menu, a player's hand and vanilla hoppers. */
public interface SidedFoodContainer extends WorldlyContainer {
    SimpleContainer storage();

    @Override default int getContainerSize() { return storage().getContainerSize(); }
    @Override default boolean isEmpty() { return storage().isEmpty(); }
    @Override default ItemStack getItem(int slot) { return storage().getItem(slot); }
    @Override default void setItem(int slot, ItemStack stack) { storage().setItem(slot, stack); }
    @Override default ItemStack removeItem(int slot, int count) { return storage().removeItem(slot, count); }
    @Override default ItemStack removeItemNoUpdate(int slot) { return storage().removeItemNoUpdate(slot); }
    @Override default void clearContent() { storage().clearContent(); }
    @Override default boolean stillValid(Player player) { return Container.stillValidBlockEntity((BlockEntity) this, player); }
    @Override default int[] getSlotsForFace(Direction side) {
        return switch (side) {
            case UP -> new int[]{0};
            case DOWN -> new int[]{2, 3};
            default -> new int[]{1};
        };
    }
    @Override default boolean canTakeItemThroughFace(int slot, ItemStack stack, Direction side) {
        return side == Direction.DOWN && (slot == 2 || slot == 3);
    }
    @Override default boolean canPlaceItemThroughFace(int slot, ItemStack stack, Direction side) {
        return (side == Direction.UP && slot == 0 || side != Direction.UP && side != Direction.DOWN && slot == 1)
                && canPlaceItem(slot, stack);
    }
}
