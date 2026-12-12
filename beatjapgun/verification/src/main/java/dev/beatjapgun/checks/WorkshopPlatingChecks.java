package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.RedesignItems;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopMenu;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

final class WorkshopPlatingChecks {
    @SuppressWarnings("removal")
    static void plating(GameTestHelper test) {
        var player = test.makeMockServerPlayerInLevel();
        var menu = new WorkshopMenu(1, player.getInventory());
        try {
            checkPlating(test, menu, player);
            checkStarFittings(test, menu, player);
            test.succeed();
        } finally {
            menu.removed(player);
            test.getLevel().getServer().getPlayerList().remove(player);
        }
    }

    private static void checkPlating(GameTestHelper test, WorkshopMenu menu, Player player) {
        var material = menu.getSlot(WorkshopMenu.PLATING_MATERIAL);
        place(menu, player, WorkshopMenu.PLATING_FITTING, new ItemStack(Armory.module(WorkshopModule.BAYONET)));
        place(menu, player, material.index, new ItemStack(Items.NETHERITE_INGOT, 2));
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.PLATE) && material.getItem().getCount() == 2,
                "A factory fitting cannot skip diamond or consume netherite");

        place(menu, player, material.index, new ItemStack(Items.GOLD_INGOT, 2));
        menu.setCarried(ItemStack.EMPTY);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.PLATE) && material.getItem().getCount() == 1
                        && MaterialTier.of(menu.platingFitting()) == MaterialTier.GOLD,
                "Plating consumes exactly one material and changes the loose fitting's tier");
        test.assertFalse(material.mayPlace(RedesignItems.COMPRESSED_ENCHANTED_GOLD.toStack()),
                "Compressed gold is a smithing material, not a fitting plating material");

        place(menu, player, material.index, new ItemStack(Items.DIAMOND, 2));
        menu.setCarried(ItemStack.EMPTY);
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.PLATE) && material.getItem().getCount() == 2,
                "Gold is a terminal branch and cannot become diamond");
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.STRIP_FITTING) && material.getItem().getCount() == 2
                        && menu.getCarried().isEmpty() && MaterialTier.of(menu.platingFitting()) == MaterialTier.FACTORY,
                "Stripping restores factory tier without a refund and leaves the material slot alone");
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.PLATE), "A stripped fitting may start the diamond route");

        place(menu, player, material.index, new ItemStack(Items.NETHER_STAR));
        menu.setCarried(ItemStack.EMPTY);
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.PLATE) && material.getItem().is(Items.NETHER_STAR),
                "A diamond fitting cannot skip netherite");
        place(menu, player, material.index, new ItemStack(Items.NETHERITE_INGOT));
        menu.setCarried(ItemStack.EMPTY);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.PLATE), "Diamond can become netherite");
        place(menu, player, material.index, new ItemStack(Items.NETHER_STAR));
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.PLATE) && material.getItem().isEmpty()
                        && MaterialTier.of(menu.platingFitting()) == MaterialTier.STAR,
                "Netherite can become a star fitting without a template");
    }

    private static void checkStarFittings(GameTestHelper test, WorkshopMenu menu, Player player) {
        var body = WeaponBody.CZECH_ZB26;
        int first = WorkshopMenu.slotFor(0), second = WorkshopMenu.slotFor(1);
        place(menu, player, 0, new ItemStack(Armory.blank(body)));
        menu.clicked(WorkshopMenu.PLATING_FITTING, 0, ContainerInput.PICKUP, player);
        menu.clicked(first, 0, ContainerInput.PICKUP, player);

        var star = new ItemStack(Armory.module(WorkshopModule.BIPOD));
        FittingItems.setTier(star, MaterialTier.STAR);
        place(menu, player, second, star.copy());
        test.assertTrue(MaterialTier.of(menu.getSlot(second).getItem()) == MaterialTier.STAR && menu.getCarried().isEmpty(),
                "A blank can accept a second star fitting");
        var preview = menu.previewGun();
        test.assertTrue(preview.is(Armory.gun(body)) && preview.get(DataComponents.CUSTOM_MODEL_DATA)
                        .strings().get(1 + WorkshopModule.BAYONET.ordinal()).equals("star"),
                "The blank's model preview includes its staged fitting tier");

        menu.setCarried(ItemStack.EMPTY);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.ASSEMBLE), "A blank with two star fittings can be assembled");
        menu.clicked(0, 0, ContainerInput.PICKUP, player);
        var sling = new ItemStack(Armory.module(WorkshopModule.SLING));
        FittingItems.setTier(sling, MaterialTier.STAR);
        player.getInventory().setItem(0, sling);
        menu.clicked(WorkshopMenu.HOTBAR_START, 0, ContainerInput.QUICK_MOVE, player);
        test.assertTrue(GunLoadout.of(menu.workpiece()).fittings().stream().filter(f -> f.tier() == MaterialTier.STAR).count() == 3
                        && player.getInventory().getItem(0).isEmpty(),
                "Shift-click can add a third star fitting to a finished gun");
        menu.clicked(second, 0, ContainerInput.PICKUP, player);
        var strings = menu.workpiece().get(DataComponents.CUSTOM_MODEL_DATA).strings();
        test.assertTrue(menu.getCarried().is(Armory.module(WorkshopModule.BIPOD)) && MaterialTier.of(menu.getCarried()) == MaterialTier.STAR
                        && strings.get(6).equals("star") && strings.get(7).equals("none") && strings.get(8).equals("star"),
                "Removing a plated bipod leaves the bayonet and sling in their model positions");
        menu.clicked(second, 0, ContainerInput.PICKUP, player);

        var captured = WeaponBody.TYPE_11_LMG;
        var starBody = new ItemStack(Armory.gun(captured));
        GunTierEffects.apply(starBody, MaterialTier.STAR, test.getLevel().registryAccess());
        starBody.setDamageValue(starBody.getMaxDamage() / 2);
        place(menu, player, 0, starBody);
        menu.setCarried(ItemStack.EMPTY);
        player.getInventory().setItem(0, star.copy());
        menu.clicked(first, 0, ContainerInput.SWAP, player);
        test.assertTrue(MaterialTier.of(menu.getSlot(first).getItem()) == MaterialTier.STAR && player.getInventory().getItem(0).isEmpty(),
                "A star fitting can be installed on a star gun body by hotkey");

        GunTierEffects.apply(menu.workpiece(), MaterialTier.COMPRESSED_GOLD, test.getLevel().registryAccess());
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.STRIP_GUN)
                        && MaterialTier.of(menu.workpiece()) == MaterialTier.FACTORY
                        && menu.workpiece().getDamageValue() == Math.round(captured.durability / 2F)
                        && MaterialTier.of(menu.getSlot(first).getItem()) == MaterialTier.STAR,
                "Stripping compressed gold restores factory tier and keeps proportional wear and fittings");
    }

    private static void place(WorkshopMenu menu, Player player, int slot, ItemStack stack) {
        menu.setCarried(stack);
        menu.clicked(slot, 0, ContainerInput.PICKUP, player);
    }
}
