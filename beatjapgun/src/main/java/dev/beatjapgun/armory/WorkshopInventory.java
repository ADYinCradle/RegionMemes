package dev.beatjapgun.armory;

import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

final class WorkshopInventory {
    private WorkshopInventory() {}

    static int take(Player player, Item item, int limit) {
        if (player.hasInfiniteMaterials()) return limit;
        var inventory = player.getInventory();
        int remaining = limit;
        for (int slot = 0; slot < inventory.getContainerSize() && remaining > 0; slot++) {
            if (inventory.getItem(slot).is(item)) remaining -= inventory.removeItem(slot, remaining).getCount();
        }
        if (remaining != limit) inventory.setChanged();
        return limit - remaining;
    }

    static void give(Player player, ItemStack stack) {
        if (!stack.isEmpty()) player.getInventory().placeItemBackInInventory(stack, Prediction.SERVER_ONLY);
    }
}
