package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WorkshopEmplacement;
import dev.beatjapgun.armory.WorkshopMenu;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

final class WorkshopEmplacementChecks {
    static void check(GameTestHelper test, Player player, WorkshopMenu menu) {
        var ids = WorkshopEmplacement.RECIPES.stream().map(r -> BuiltInRegistries.ITEM.getKey(r.result())).toList();
        test.assertTrue(ids.equals(List.of(Armory.id("maxim_type24"), Armory.id("mortar_82"), Armory.id("barrel_projector"))),
                "Only the three workshop kits are available");
        player.containerMenu = menu;
        var inv = player.getInventory();
        inv.setItem(0, Armory.GUN_BARREL.toStack(2));
        inv.setItem(1, Armory.STEEL_INGOT.toStack(3));
        inv.setItem(9, Armory.STEEL_INGOT.toStack(8));
        inv.setItem(2, new ItemStack(Items.REDSTONE, 3));
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.SHOW_KITS) && !menu.getSlot(WorkshopMenu.BARREL).isActive(),
                "Switching pages keeps staged parts off the kit board");
        reject(test, player, menu, "Missing redstone");
        inv.getItem(2).grow(1);
        for (int i = 3; i < inv.getNonEquipmentItems().size(); i++)
            if (inv.getItem(i).isEmpty()) inv.setItem(i, new ItemStack(Items.STONE));
        reject(test, player, menu, "Full inventory");

        inv.setItem(3, ItemStack.EMPTY);
        var result = BuiltInRegistries.ITEM.getValue(ids.getFirst());
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.makeKitButton(0))
                        && ItemStack.matches(inv.getItem(3), result.getDefaultInstance()) && menu.getCarried().isEmpty()
                        && inv.countItem(Armory.GUN_BARREL.get()) == 0 && inv.countItem(Armory.STEEL_INGOT.get()) == 1
                        && inv.countItem(Items.REDSTONE) == 0, "One default kit consumes only the listed inventory materials");
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.SHOW_BLANKS) && menu.canMakeBlank(),
                "The original blank and all staged parts remain available");
        inv.clearContent();
    }

    private static void reject(GameTestHelper test, Player player, WorkshopMenu menu, String reason) {
        var items = player.getInventory().getNonEquipmentItems();
        var before = items.stream().map(ItemStack::copy).toList();
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.makeKitButton(0)) && ItemStack.listMatches(before, items),
                reason + " must leave the inventory unchanged");
    }
}
