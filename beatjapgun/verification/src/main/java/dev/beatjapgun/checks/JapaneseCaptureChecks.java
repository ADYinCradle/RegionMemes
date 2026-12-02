package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.HistoricGun;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

final class JapaneseCaptureChecks {
    static void lootTables(GameTestHelper test) {
        var level = test.getLevel();
        var random = RandomSource.create(1729);
        var fortress = ResourceKey.create(Registries.LOOT_TABLE, Identifier.withDefaultNamespace("chests/nether_bridge"));
        var fortressTable = level.getServer().reloadableRegistries().getLootTable(fortress);
        var chest = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, Vec3.ZERO).create(LootContextParamSets.CHEST);
        int chestGuns = 0;
        boolean vanillaLoot = false;
        for (int roll = 0; roll < 256; roll++) {
            for (var stack : fortressTable.getRandomItems(chest, random)) {
                if (isJapaneseGun(stack)) {
                    assertDurability(test, stack, .4, .9);
                    chestGuns++;
                } else if (!stack.is(Armory.RIFLE_AMMO.get()) && !stack.is(Armory.PISTOL_AMMO.get())) {
                    vanillaLoot = true;
                }
            }
        }
        test.assertTrue(chestGuns >= 25 && chestGuns <= 80 && vanillaLoot, "Fortress loot adds the Japanese cache to existing loot");
        test.succeed();
    }

    private static boolean isJapaneseGun(ItemStack stack) {
        return stack.getItem() instanceof HistoricGun gun && gun.body.faction.equals("japan");
    }

    private static void assertDurability(GameTestHelper test, ItemStack stack, double min, double max) {
        double remaining = 1 - (double) stack.getDamageValue() / stack.getMaxDamage();
        test.assertTrue(remaining >= min && remaining <= max + 1.0 / stack.getMaxDamage(),
                "Captured gun is damaged within its loot table range");
    }
}
