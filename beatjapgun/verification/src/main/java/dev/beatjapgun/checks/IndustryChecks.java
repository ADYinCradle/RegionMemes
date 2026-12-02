package dev.beatjapgun.checks;

import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopMenu;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.industry.MaterialTier;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;

final class IndustryChecks {
    static void materials(GameTestHelper test) {
        var ingots = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots"));
        var steel = Armory.STEEL_INGOT.get().builtInRegistryHolder();
        test.assertTrue(steel.is(Armory.STEEL_INGOTS) && steel.is(ingots), "Steel is in both common ingot tags");
        test.assertTrue(Armory.BRASS_INGOT.get().builtInRegistryHolder().is(Armory.BRASS_INGOTS),
                "Brass is in the common brass tag");
        for (var body : WeaponBody.values()) {
            test.assertTrue(Armory.gun(body).builtInRegistryHolder().is(Armory.UPGRADEABLE_GUNS), "Upgradeable gun " + body.id());
        }
        for (var part : WorkshopModule.values()) {
            test.assertTrue(Armory.module(part).builtInRegistryHolder().is(Armory.FITTINGS), "Workshop fitting " + part.getSerializedName());
        }
        for (var part : List.of("bayonet", "bipod", "sling")) {
            var item = BuiltInRegistries.ITEM.getValue(Armory.id(part));
            test.assertTrue(item.builtInRegistryHolder().is(Armory.FITTINGS), "Loose fitting " + part);
        }

        var saveOps = test.getLevel().registryAccess().createSerializationContext(JsonOps.INSTANCE);
        var gun = new ItemStack(Armory.gun(WeaponBody.BERGMANN_MP18));
        test.assertTrue(MaterialTier.of(gun) == MaterialTier.FACTORY, "Missing tier defaults to factory");
        gun.set(Armory.MATERIAL_TIER.get(), MaterialTier.DIAMOND);
        var savedGun = ItemStack.CODEC.encodeStart(saveOps, gun).getOrThrow();
        test.assertTrue(savedGun.getAsJsonObject().getAsJsonObject("components").get("beatjapgun:material_tier").getAsString().equals("diamond")
                && MaterialTier.of(ItemStack.CODEC.parse(saveOps, savedGun).getOrThrow()) == MaterialTier.DIAMOND,
                "Tier saves as a lowercase name and reloads");

        var blueprint = new ItemStack(Armory.GUN_BLUEPRINT.get());
        var target = Armory.BLUEPRINT_GUN.get();
        test.assertTrue(WeaponBody.BERGMANN_MP18.id().equals(blueprint.get(target)), "New blueprint targets the MP18");
        blueprint.set(target, WeaponBody.CZECH_ZB26.id());
        var savedBlueprint = ItemStack.CODEC.encodeStart(saveOps, blueprint).getOrThrow();
        var reloaded = ItemStack.CODEC.parse(saveOps, savedBlueprint).getOrThrow();
        test.assertTrue(WeaponBody.CZECH_ZB26.id().equals(reloaded.get(target)), "Blueprint retains its gun ID");
        test.succeed();
    }

    @SuppressWarnings("removal")
    static void fittingTiers(GameTestHelper test) {
        var body = WeaponBody.TYPE_11_LMG;
        var gun = new ItemStack(Armory.gun(body));
        double[] ranges = {52.5, 52.5, 54.6, 56.7, 58.8};
        int[] quickReloads = {38, 35, 36, 35, 34};
        int[] magazineReloads = {50, 43, 48, 45, 43};
        for (var tier : MaterialTier.values()) {
            int index = tier.ordinal();
            var state = GunLoadout.of(gun).changeModule(gun, body, 0, WorkshopModule.CALIBRATION_SCREW, tier);
            test.assertTrue(Math.abs(state.range(body, MaterialTier.GOLD) - ranges[index]) < 1e-9, tier + " calibration range");
            state = state.changeModule(gun, body, 0, WorkshopModule.QUICK_RELEASE, tier);
            test.assertTrue(state.reloadTicks(body) == quickReloads[index], tier + " quick release reload time");
            state = state.changeModule(gun, body, 0, WorkshopModule.EXTENDED_MAGAZINE, tier);
            test.assertTrue(state.reloadTicks(body) == magazineReloads[index] && state.capacity(body) == 45,
                    tier + " extended magazine reload time and capacity");
        }
        var both = GunLoadout.of(gun).changeModule(gun, body, 1, WorkshopModule.QUICK_RELEASE, MaterialTier.DIAMOND);
        test.assertTrue(both.reloadTicks(body) == 31, "Fitting reload multipliers combine before rounding");
        both = both.changeModule(gun, body, 0, WorkshopModule.EXTENDED_MAGAZINE, MaterialTier.NETHERITE)
                .changeModule(gun, body, 1, WorkshopModule.QUICK_RELEASE);
        test.assertTrue(both.reloadTicks(body, MaterialTier.GOLD) == 30,
                "Gun and fitting reload multipliers combine before rounding");

        var player = test.makeMockServerPlayerInLevel();
        var menu = new WorkshopMenu(1, player.getInventory());
        menu.setCarried(new ItemStack(Armory.gun(body)));
        menu.clicked(0, 0, ContainerInput.PICKUP, player);
        int first = WorkshopMenu.slotFor(0), second = WorkshopMenu.slotFor(1);
        var scope = Armory.module(WorkshopModule.SCOPE);
        var gold = new ItemStack(scope);
        test.assertTrue(gold.get(DataComponents.CUSTOM_MODEL_DATA).strings().equals(List.of("factory")), "Loose fitting starts with factory model data");
        FittingItems.setTier(gold, MaterialTier.GOLD);
        menu.setCarried(gold);
        menu.clicked(first, 0, ContainerInput.PICKUP, player);
        var diamond = new ItemStack(scope);
        FittingItems.setTier(diamond, MaterialTier.DIAMOND);
        menu.setCarried(diamond);
        menu.clicked(second, 0, ContainerInput.PICKUP, player);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.ASSEMBLE), "Retrieve the captured gun with tiered scopes");

        var fitted = menu.getCarried();
        var loadout = GunLoadout.of(fitted);
        var saveOps = test.getLevel().registryAccess().createSerializationContext(JsonOps.INSTANCE);
        var saved = ItemStack.CODEC.encodeStart(saveOps, fitted).getOrThrow();
        var reloaded = ItemStack.CODEC.parse(saveOps, saved).getOrThrow();
        var model = reloaded.get(DataComponents.CUSTOM_MODEL_DATA);
        test.assertTrue(loadout.fittings().equals(List.of(new GunLoadout.Fitting(0, WorkshopModule.SCOPE, MaterialTier.GOLD),
                        new GunLoadout.Fitting(1, WorkshopModule.SCOPE, MaterialTier.DIAMOND)))
                        && GunLoadout.of(reloaded).equals(loadout) && model.flags().equals(List.of(true, false))
                        && model.strings().equals(List.of("factory", "none", "none", "diamond", "none", "none")),
                "Both fitting tiers survive saving and the highest tier drives the scope model");

        menu.clicked(0, 0, ContainerInput.PICKUP, player);
        fitted = menu.workpiece();
        menu.setCarried(new ItemStack(scope));
        menu.clicked(second, 0, ContainerInput.PICKUP, player);
        var detached = menu.getCarried();
        test.assertTrue(detached.is(scope) && MaterialTier.of(detached) == MaterialTier.DIAMOND
                        && detached.get(DataComponents.CUSTOM_MODEL_DATA).strings().equals(List.of("diamond"))
                        && GunLoadout.of(fitted).fittingAt(1).tier() == MaterialTier.FACTORY
                        && fitted.get(DataComponents.CUSTOM_MODEL_DATA).strings().get(1 + WorkshopModule.SCOPE.ordinal()).equals("gold"),
                "Swapping the same kind of fitting preserves both tiers and refreshes the model");
        menu.removed(player);
        test.getLevel().getServer().getPlayerList().remove(player);
        test.succeed();
    }
}
