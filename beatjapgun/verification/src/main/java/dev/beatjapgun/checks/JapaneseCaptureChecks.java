package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.HistoricGun;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

final class JapaneseCaptureChecks {
    private static final ResourceKey<LootTable> CAPTURE =
            ResourceKey.create(Registries.LOOT_TABLE, Armory.id("entities/japanese_capture"));

    static void lootTables(GameTestHelper test) {
        var level = test.getLevel();
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, new BlockPos(1, 1, 1));
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var source = level.damageSources().playerAttack(player);
        var table = level.getServer().reloadableRegistries().getLootTable(CAPTURE);
        var params = deathParams(level, target, source, player);
        int baseline = gunRolls(test, table, params);
        test.assertTrue(baseline >= 235 && baseline <= 420, "Expected about 8% guns, got " + baseline + "/4096");

        var sword = new ItemStack(Items.IRON_SWORD);
        sword.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.LOOTING), 3);
        player.setItemInHand(InteractionHand.MAIN_HAND, sword);
        int withLooting = gunRolls(test, table, deathParams(level, target, level.damageSources().playerAttack(player), player));
        test.assertTrue(withLooting >= 460 && withLooting <= 685, "Expected about 14% guns with Looting III, got " + withLooting + "/4096");
        var uncredited = deathParams(level, target, level.damageSources().generic(), null);
        var random = RandomSource.create(1729);
        for (int i = 0; i < 32; i++) test.assertTrue(table.getRandomItems(uncredited, random).isEmpty(), "No capture without player credit");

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
                } else if (!stack.is(Armory.RIFLE_ROUND.get()) && !stack.is(Armory.PISTOL_ROUND.get())) {
                    vanillaLoot = true;
                }
            }
        }
        test.assertTrue(chestGuns >= 25 && chestGuns <= 80 && vanillaLoot, "Fortress loot adds the Japanese cache to existing loot");
        target.discard();
        test.succeed();
    }

    private static int gunRolls(GameTestHelper test, LootTable table, LootParams params) {
        var random = RandomSource.create(86639);
        int guns = 0, ammo = 0;
        for (int roll = 0; roll < 4096; roll++) {
            for (var stack : table.getRandomItems(params, random)) {
                if (isJapaneseGun(stack)) {
                    assertDurability(test, stack, .3, .8);
                    guns++;
                } else {
                    test.assertTrue(stack.is(Armory.RIFLE_ROUND.get()) && stack.getCount() >= 2 && stack.getCount() <= 6,
                            "Soldier loot contains only captured guns and 2–6 rifle rounds");
                    ammo++;
                }
            }
        }
        test.assertTrue(ammo >= 1080 && ammo <= 1380, "Expected about 30% rifle ammo, got " + ammo + "/4096");
        return guns;
    }

    @SuppressWarnings("removal")
    static void soldierDrops(GameTestHelper test) {
        var level = test.getLevel();
        var server = level.getServer();
        var player = test.makeMockServerPlayerInLevel();
        var pos = new BlockPos(1, 1, 1);
        player.setPos(test.absoluteVec(new Vec3(1.5, 1, 2.5)));
        var type = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.fromNamespaceAndPath("beatjap", "japanese_soldier")).orElseThrow();
        var soldier = (LivingEntity) test.spawn(type, pos);
        try {
            var source = level.damageSources().playerAttack(player);
            var params = deathParams(level, soldier, source, player);
            var table = server.reloadableRegistries().getLootTable(CAPTURE);
            var sequences = server.getRandomSequences();
            List<ItemStack> expected = List.of();
            long seed = 0;
            for (; seed < 128; seed++) {
                sequences.reset(CAPTURE.identifier(), seed);
                expected = table.getRandomItems(params);
                if (expected.stream().anyMatch(JapaneseCaptureChecks::isJapaneseGun)) break;
            }
            test.assertTrue(seed < 128, "Expected a deterministic soldier roll containing a gun");
            sequences.reset(CAPTURE.identifier(), seed);
            soldier.hurtServer(level, source, soldier.getMaxHealth() * 4);
            test.assertTrue(soldier.isDeadOrDying(), "Player lands a lethal hit on a Japanese soldier");
            var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(test.absolutePos(pos)).inflate(1));
            for (var stack : expected) {
                test.assertTrue(drops.stream().map(ItemEntity::getItem).anyMatch(actual ->
                                ItemStack.isSameItemSameComponents(stack, actual) && stack.getCount() == actual.getCount()),
                        "Soldier death drops the seeded capture loot: " + stack);
            }
        } finally {
            server.getPlayerList().remove(player);
        }
        test.succeed();
    }

    private static LootParams deathParams(ServerLevel level, Entity victim, DamageSource source, Player player) {
        return new LootParams.Builder(level)
                .withParameter(LootContextParams.THIS_ENTITY, victim)
                .withParameter(LootContextParams.ORIGIN, victim.position())
                .withParameter(LootContextParams.DAMAGE_SOURCE, source)
                .withOptionalParameter(LootContextParams.ATTACKING_ENTITY, source.getEntity())
                .withOptionalParameter(LootContextParams.DIRECT_ATTACKING_ENTITY, source.getDirectEntity())
                .withOptionalParameter(LootContextParams.LAST_DAMAGE_PLAYER, player)
                .withLuck(player == null ? 0 : player.getLuck())
                .create(LootContextParamSets.ENTITY);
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
