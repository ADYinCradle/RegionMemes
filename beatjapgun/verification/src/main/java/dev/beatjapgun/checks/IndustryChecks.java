package dev.beatjapgun.checks;

import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopMenu;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.industry.FittingStats;
import dev.beatjapgun.industry.GunTierEffects;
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

    static void redesignRegistry(GameTestHelper test) {
        var items = BuiltInRegistries.ITEM;
        for (var name : List.of("compressed_enchanted_gold",
                "iron_plate_insert", "iron_plate_insert_broken", "carburized_steel_plate", "carburized_steel_plate_broken",
                "diamond_laminate_plate", "diamond_laminate_plate_broken", "netherite_lined_plate", "netherite_lined_plate_broken",
                "copper_wire_coil", "electric_motor", "rubber", "diesel_bucket", "wrench",
                "armor_steel_sheet", "engine", "track_link", "tire")) {
            test.assertTrue(items.containsKey(Armory.id(name)), "Registered redesign item " + name);
        }
        for (var name : List.of("diesel_bucket", "wrench")) {
            test.assertTrue(new ItemStack(items.getValue(Armory.id(name))).getMaxStackSize() == 1, "Unstackable " + name);
        }

        var body = WeaponBody.C96;
        var gun = new ItemStack(Armory.gun(body));
        gun.set(Armory.MATERIAL_TIER.get(), MaterialTier.COMPRESSED_GOLD);
        var ops = test.getLevel().registryAccess().createSerializationContext(JsonOps.INSTANCE);
        var saved = ItemStack.CODEC.encodeStart(ops, gun).getOrThrow();
        var tier = MaterialTier.of(ItemStack.CODEC.parse(ops, saved).getOrThrow());
        test.assertTrue(saved.getAsJsonObject().getAsJsonObject("components").get("beatjapgun:material_tier").getAsString().equals("compressed_gold")
                && tier == MaterialTier.COMPRESSED_GOLD, "Compressed gold tier saves and reloads");
        test.assertTrue(GunTierEffects.maxDamage(body, tier) == 173 && GunTierEffects.enchantability(tier) == 30,
                "Compressed gold durability and enchantability");
        test.assertTrue(FittingStats.of(MaterialTier.GOLD).equals(FittingStats.of(tier)), "Fitting stats fall back to gold");
        test.succeed();
    }

    @SuppressWarnings("removal")
    static void fittingTiers(GameTestHelper test) {
        var body = WeaponBody.TYPE_11_LMG;
        var gun = new ItemStack(Armory.gun(body));
        double[] ranges = {52.5, 52.5, 54.6, 56.7, 58.8, 52.5};
        int[] quickReloads = {38, 35, 36, 35, 33, 35};
        int[] magazineReloads = {50, 44, 48, 45, 43, 44};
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
        test.assertTrue(both.reloadTicks(body) == 32, "Fitting reload multipliers combine before rounding");
        both = both.changeModule(gun, body, 0, WorkshopModule.EXTENDED_MAGAZINE, MaterialTier.NETHERITE)
                .changeModule(gun, body, 1, WorkshopModule.QUICK_RELEASE);
        test.assertTrue(both.reloadTicks(body, MaterialTier.GOLD) == 30,
                "Gun and fitting reload multipliers combine before rounding");
        test.assertTrue(both.reloadTicks(body, MaterialTier.COMPRESSED_GOLD, .65 * .64) == 13,
                "Stacked reload bonuses respect the 25% floor, rounded up from 12.5 ticks");
        var aim = new GunLoadout(0, List.of(new GunLoadout.Fitting(0, WorkshopModule.BUDDY_PORTRAIT, MaterialTier.GOLD),
                new GunLoadout.Fitting(1, WorkshopModule.SCOPE, MaterialTier.STAR),
                new GunLoadout.Fitting(2, WorkshopModule.CALIBRATION_SCREW, MaterialTier.GOLD)));
        test.assertTrue(Math.abs(aim.aimTimeMultiplier(MaterialTier.FACTORY) - .95 * .80 * .90) < 1e-9
                        && aim.aimTimeMultiplier(MaterialTier.COMPRESSED_GOLD) == .60 && aim.scopeSwayMultiplier() == .80F,
                "Portrait, scope and calibration combine with the body up to the 60% aim floor");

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
                        && model.strings().equals(List.of("factory", "none", "none", "diamond", "none", "none", "none", "none", "none")),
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
