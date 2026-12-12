package dev.beatjapgun.power.io;

import net.minecraft.core.Direction;
import net.minecraft.network.Connection;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.ValueInput;
import net.neoforged.neoforge.common.extensions.IBlockEntityExtension;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;
import org.jspecify.annotations.Nullable;

public interface MachineIO extends WorldlyContainer, IBlockEntityExtension {
    ItemFaces itemFaces();
    boolean canOpen(Player player);

    default void transferItems(ServerLevel level) { itemFaces().tick(level, this); }

    /** Extra constraints for active stocking of an empty input slot. */
    default boolean needsInput(int slot, ItemStack stack) { return true; }

    static @Nullable WorldlyContainerWrapper handler(MachineIO machine, @Nullable Direction side) {
        // An unsided wrapper skips canTakeItemThroughFace entirely.
        return side == null ? null : new WorldlyContainerWrapper(machine, side);
    }

    @Override default int[] getSlotsForFace(Direction side) {
        return itemFaces().slots(itemFaces().activeMode(side));
    }

    @Override default boolean canPlaceItemThroughFace(int slot, ItemStack stack, @Nullable Direction side) {
        if (side == null) return false;
        var mode = itemFaces().activeMode(side);
        return mode.canInsert() && contains(itemFaces().slots(mode), slot) && acceptsInput(slot, stack, mode);
    }

    default boolean acceptsInput(int slot, ItemStack stack, FaceMode mode) { return canPlaceItem(slot, stack); }

    @Override default boolean canTakeItemThroughFace(int slot, ItemStack stack, Direction side) {
        return itemFaces().activeMode(side).canExtract() && contains(itemFaces().slots(FaceMode.OUTPUT), slot);
    }

    private static boolean contains(int[] slots, int slot) {
        for (int index : slots) if (slot == index) return true;
        return false;
    }

    @Override default void handleUpdateTag(ValueInput input) { itemFaces().load(input); }
    @Override default void onDataPacket(Connection net, ValueInput input) { itemFaces().load(input); }
}
