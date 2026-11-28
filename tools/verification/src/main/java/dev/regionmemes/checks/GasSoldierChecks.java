package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.JapaneseGasSoldier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;

final class GasSoldierChecks {
    private static final BlockPos START = new BlockPos(0, 1, 0);
    private static final BlockPos TARGET = new BlockPos(3, 1, 0);

    static void combat(GameTestHelper test) {
        for (int x = 0; x <= 4; x++) {
            for (int z = -2; z <= 2; z++) {
                test.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        for (int y = 1; y <= 4; y++) {
            for (int z = -2; z <= 2; z++) {
                test.setBlock(new BlockPos(4, y, z), Blocks.STONE);
            }
        }
        var type = Beatjap.JAPANESE_GAS_SOLDIER.get();
        var gasSoldier = test.spawn(type, START);
        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, TARGET);
        var level = test.getLevel();

        test.assertTrue(gasSoldier.getHealth() == 20.0F && gasSoldier.getArmorValue() == 3,
                "Gas soldier health or armor is incorrect");
        test.assertTrue(gasSoldier.getAttributeValue(Attributes.FOLLOW_RANGE) == 24.5, "Gas soldier follow range is incorrect");
        test.assertTrue(!gasSoldier.addEffect(new MobEffectInstance(MobEffects.POISON, 100, 1)), "Gas soldier accepted poison");
        test.assertTrue(gasSoldier.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 100)),
                "Gas soldier incorrectly rejected regeneration");

        var egg = BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "japanese_gas_soldier_spawn_egg"));
        test.assertTrue(SpawnEggItem.getType(new ItemStack(egg)) == type, "Gas soldier spawn egg points to the wrong entity");
        checkLoot(test, gasSoldier);

        var bounds = new AABB(test.absolutePos(TARGET)).inflate(25.0);
        float initialHealth = villager.getHealth();
        test.startSequence()
                .thenExecuteAfter(35, () -> {
                    test.assertTrue(villager.getHealth() == initialHealth, "Gas soldier damaged a nearby target before its first throw");
                    test.assertTrue(gasSoldier.getTarget() == villager, "Gas soldier did not target the villager");
                })
                .thenWaitUntil(() -> {
                    var clouds = level.getEntities(EntityTypes.AREA_EFFECT_CLOUD, bounds, cloud -> cloud.getOwner() == gasSoldier
                            && cloud.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY).is(Potions.POISON));
                    test.assertTrue(!clouds.isEmpty(), "Gas soldier did not create a lingering poison cloud");
                    clouds.forEach(Entity::discard);
                })
                .thenExecute(() -> {
                    gasSoldier.discard();
                    villager.discard();
                })
                .thenSucceed();
    }

    static void alerts(GameTestHelper test) {
        var infantry = test.spawn(Beatjap.JAPANESE_SOLDIER.get(), START);
        var gasType = Beatjap.JAPANESE_GAS_SOLDIER.get();
        var gasSoldier = test.spawn(gasType, START.east());
        var attacker = test.spawnWithNoFreeWill(EntityTypes.PIG, TARGET);
        var level = test.getLevel();
        var attack = level.damageSources().mobAttack(attacker);
        test.assertTrue(infantry.isAlliedTo(gasSoldier), "Infantry and gas soldier are not faction allies");

        test.startSequence()
                .thenExecuteAfter(2, () -> infantry.hurtServer(level, attack, 1.0F))
                .thenWaitUntil(() -> test.assertTrue(gasSoldier.getTarget() == attacker, "Infantry did not alert the gas soldier"))
                .thenExecute(() -> {
                    var other = test.spawn(gasType, START.east(2));
                    gasSoldier.hurtServer(level, attack, 1.0F);
                    test.startSequence()
                            .thenWaitUntil(() -> test.assertTrue(other.getTarget() == attacker, "Gas soldier did not alert its own kind"))
                            .thenExecute(() -> {
                                infantry.discard();
                                gasSoldier.discard();
                                other.discard();
                                attacker.discard();
                            })
                            .thenSucceed();
                });
    }

    private static void checkLoot(GameTestHelper test, JapaneseGasSoldier gasSoldier) {
        var level = test.getLevel();
        var loot = level.getServer().reloadableRegistries().getLootTable(gasSoldier.getLootTable().orElseThrow());
        var params = new LootParams.Builder(level)
                .withParameter(LootContextParams.THIS_ENTITY, gasSoldier)
                .withParameter(LootContextParams.ORIGIN, gasSoldier.position())
                .withParameter(LootContextParams.DAMAGE_SOURCE, level.damageSources().generic())
                .create(LootContextParamSets.ENTITY);
        var seeds = RandomSource.create(24L);
        for (int i = 0; i < 64; i++) {
            long seed = seeds.nextLong();
            boolean expectedDrop = RandomSource.create(seed).nextFloat() < 0.2F;
            var drops = loot.getRandomItems(params, seed);
            test.assertTrue(drops.size() == (expectedDrop ? 1 : 0), "Gas soldier drop chance is incorrect");
            if (expectedDrop) {
                var bottle = drops.getFirst();
                test.assertTrue(bottle.is(Items.POTION) && bottle.getCount() == 1
                        && bottle.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY).is(Potions.POISON),
                        "Gas soldier did not drop one drinkable poison potion");
            }
        }
    }
}
