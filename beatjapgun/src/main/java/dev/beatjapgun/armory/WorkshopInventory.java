package dev.beatjapgun.armory;

import net.minecraft.util.Prediction;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

final class WorkshopInventory {
    private WorkshopInventory() {}

    static WorkshopMenu.KitPlan plan(Inventory inventory, WorkshopEmplacement recipe) {
        var stacks = inventory.getNonEquipmentItems();
        int[] costs = new int[stacks.size()];
        int[] missing = new int[recipe.materials().size()];
        for (int i = 0; i < missing.length; i++) {
            var material = recipe.materials().get(i);
            int left = material.count();
            for (int slot = 0; slot < stacks.size() && left > 0; slot++) {
                var stack = stacks.get(slot);
                if (!material.accepts().test(stack)) continue;
                int used = Math.min(left, stack.getCount() - costs[slot]);
                costs[slot] += used;
                left -= used;
            }
            missing[i] = left;
        }

        var result = recipe.result().getDefaultInstance();
        int output = inventory.getFreeSlot();
        for (int slot = 0; slot < stacks.size(); slot++) {
            var stack = stacks.get(slot);
            if (ItemStack.isSameItemSameComponents(stack, result) && stack.getCount() < stack.getMaxStackSize()) {
                output = slot;
                break;
            }
        }
        return new WorkshopMenu.KitPlan(costs, missing, output);
    }

    static boolean makeKit(Inventory inventory, WorkshopEmplacement recipe) {
        var plan = plan(inventory, recipe);
        if (!plan.ready()) return false;
        for (int slot = 0; slot < plan.costs().length; slot++) {
            if (plan.costs()[slot] > 0) inventory.removeItem(slot, plan.costs()[slot]);
        }
        var output = inventory.getItem(plan.output());
        if (output.isEmpty()) inventory.setItem(plan.output(), recipe.result().getDefaultInstance());
        else output.grow(1);
        inventory.setChanged();
        return true;
    }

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
