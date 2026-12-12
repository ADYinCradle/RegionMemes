package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.RedesignItems;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.industry.MaterialTier;
import java.util.EnumMap;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.SmithingMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;

final class SmithingChecks {
    private record Upgrade(MaterialTier from, MaterialTier to, Item template, Item addition, int maxDamage) {}

    static void upgrades(GameTestHelper test) {
        var level = test.getLevel();
        var table = new BlockPos(0, 1, 0);
        test.setBlock(table, Blocks.SMITHING_TABLE);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = new SmithingMenu(1, player.getInventory(), ContainerLevelAccess.create(level, test.absolutePos(table)));

        var body = WeaponBody.C96;
        var gun = new ItemStack(Armory.gun(body));
        var loadout = new GunLoadout(3, List.of(new GunLoadout.Fitting(0, WorkshopModule.SCOPE, MaterialTier.DIAMOND)));
        gun.set(Armory.LOADOUT.get(), loadout);
        gun.setDamageValue(body.durability / 2);
        gun.set(DataComponents.CUSTOM_NAME, Component.literal("Range test"));
        gun.set(DataComponents.REPAIR_COST, 4);
        var unbreaking = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.UNBREAKING);
        gun.enchant(unbreaking, 2);

        var ordnance = Armory.ORDNANCE_UPGRADE_TEMPLATE.get();
        var netherite = Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE;
        var upgrades = List.of(
                new Upgrade(MaterialTier.FACTORY, MaterialTier.GOLD, ordnance, Items.GOLD_INGOT, 86),
                new Upgrade(MaterialTier.GOLD, MaterialTier.COMPRESSED_GOLD, ordnance, RedesignItems.COMPRESSED_ENCHANTED_GOLD.get(), 173),
                new Upgrade(MaterialTier.FACTORY, MaterialTier.DIAMOND, ordnance, Items.DIAMOND, 288),
                new Upgrade(MaterialTier.DIAMOND, MaterialTier.NETHERITE, netherite, Items.NETHERITE_INGOT, 432),
                new Upgrade(MaterialTier.NETHERITE, MaterialTier.STAR, ordnance, Items.NETHER_STAR, 576));
        var guns = new EnumMap<MaterialTier, ItemStack>(MaterialTier.class);
        guns.put(MaterialTier.FACTORY, gun);

        for (var upgrade : upgrades) {
            var base = guns.get(upgrade.from()).copy();
            var result = stage(test, menu, upgrade.template(), base, upgrade.addition());
            test.assertTrue(ItemStack.matches(base, guns.get(upgrade.from())), "Preview keeps the base gun intact");
            test.assertTrue(result.is(gun.getItem()) && MaterialTier.of(result) == upgrade.to(),
                    "Expected smithing result: " + upgrade.to());
            test.assertTrue(result.getMaxDamage() == upgrade.maxDamage() && result.getDamageValue() == Math.round(upgrade.maxDamage() / 2F),
                    "Smithing rescales wear: " + upgrade.to());
            test.assertTrue(GunLoadout.of(result).equals(loadout)
                            && result.getEnchantments().equals(gun.getEnchantments())
                            && gun.get(DataComponents.CUSTOM_NAME).equals(result.get(DataComponents.CUSTOM_NAME))
                            && gun.get(DataComponents.REPAIR_COST).equals(result.get(DataComponents.REPAIR_COST)),
                    "Smithing preserves fittings, rounds, enchantments, name and repair cost: " + upgrade.to());
            var model = result.get(DataComponents.CUSTOM_MODEL_DATA);
            test.assertTrue(model.strings().getFirst().equals(upgrade.to().getSerializedName())
                            && model.strings().get(1 + WorkshopModule.SCOPE.ordinal()).equals("diamond")
                            && model.flags().getFirst(), "Smithing updates gun and fitting model data");
            menu.clicked(SmithingMenu.RESULT_SLOT, 0, ContainerInput.PICKUP, player);
            test.assertTrue(ItemStack.matches(menu.getCarried(), result)
                            && !menu.getSlot(SmithingMenu.TEMPLATE_SLOT).hasItem()
                            && !menu.getSlot(SmithingMenu.BASE_SLOT).hasItem()
                            && !menu.getSlot(SmithingMenu.ADDITIONAL_SLOT).hasItem(),
                    "Taking the result consumes the three inputs");
            guns.put(upgrade.to(), menu.getCarried());
            menu.setCarried(ItemStack.EMPTY);
        }

        for (var upgrade : upgrades) {
            for (var entry : guns.entrySet()) {
                if (entry.getKey() == upgrade.from()) continue;
                var result = stage(test, menu, upgrade.template(), entry.getValue().copy(), upgrade.addition());
                test.assertTrue(result.isEmpty(), "Unexpected upgrade: " + entry.getKey() + " > " + upgrade.to());
            }
        }

        var starFitting = guns.get(MaterialTier.DIAMOND).copy();
        starFitting.set(Armory.LOADOUT.get(),
                new GunLoadout(loadout.rounds(), List.of(new GunLoadout.Fitting(0, WorkshopModule.SCOPE, MaterialTier.STAR))));
        var netheriteWithStar = stage(test, menu, netherite, starFitting, Items.NETHERITE_INGOT);
        test.assertTrue(MaterialTier.of(netheriteWithStar) == MaterialTier.NETHERITE,
                "A star fitting can stay on a netherite gun body");
        var starWithStar = stage(test, menu, ordnance, netheriteWithStar, Items.NETHER_STAR);
        test.assertTrue(MaterialTier.of(starWithStar) == MaterialTier.STAR
                        && GunLoadout.of(starWithStar).equals(GunLoadout.of(starFitting)),
                "A gun with a star fitting can upgrade to a star body and retain the fitting");
        test.assertTrue(stage(test, menu, netherite, new ItemStack(Items.DIAMOND_CHESTPLATE), Items.NETHERITE_INGOT)
                .is(Items.NETHERITE_CHESTPLATE), "Vanilla netherite smithing still works");
        test.succeed();
    }

    private static ItemStack stage(GameTestHelper test, SmithingMenu menu, Item template, ItemStack base, Item addition) {
        var inputs = List.of(new ItemStack(template), base, new ItemStack(addition));
        for (int index = 0; index < inputs.size(); index++) {
            var slot = menu.getSlot(index);
            var stack = inputs.get(index);
            test.assertTrue(slot.mayPlace(stack), "Smithing slot " + index + " accepts " + stack);
            slot.set(stack);
        }
        return menu.getSlot(SmithingMenu.RESULT_SLOT).getItem().copy();
    }
}
