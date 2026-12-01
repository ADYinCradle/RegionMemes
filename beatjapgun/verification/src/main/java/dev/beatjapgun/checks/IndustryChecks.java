package dev.beatjapgun.checks;

import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.industry.MaterialTier;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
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
}
