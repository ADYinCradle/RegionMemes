package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierTier;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

final class JapaneseCaptureCheck {
    private static final BlockPos SOLDIER = new BlockPos(1, 1, 1);
    private static final Identifier RIFLE_AMMO = Identifier.fromNamespaceAndPath("beatjapgun", "rifle_ammo");
    private static ModConfigSpec captureConfig;

    private JapaneseCaptureCheck() {}

    static void listenForConfig() {
        ModList.get().getModContainerById(Beatjap.MOD_ID).orElseThrow().getEventBus()
                .addListener((ModConfigEvent.Loading event) -> {
                    if (event.getConfig().getFileName().equals("beatjap-capture-server.toml")) {
                        captureConfig = (ModConfigSpec) event.getConfig().getSpec();
                    }
                });
    }

    static void normal(GameTestHelper test) {
        checkCapture(test, SoldierTier.PRIVATE, "normal_chance", List.of("type_38", "type_99_rifle"));
    }

    static void officer(GameTestHelper test) {
        checkCapture(test, SoldierTier.COMPANY, "officer_chance", List.of("type_11_lmg", "type_96_lmg", "nambu_type14", "type_100"));
    }

    static void withoutGuns(GameTestHelper test) {
        test.assertTrue(!ModList.get().isLoaded("beatjapgun"), "The gun mod must be absent");
        var drops = killSoldier(test, SoldierTier.PRIVATE, "normal_chance");
        test.assertTrue(drops.isEmpty(), "No capture drops when the configured items are missing");
        test.succeed();
    }

    private static void checkCapture(GameTestHelper test, SoldierTier tier, String chanceKey, List<String> guns) {
        var drops = killSoldier(test, tier, chanceKey);
        var weapons = drops.stream().filter(stack -> !id(stack).equals(RIFLE_AMMO)).toList();
        test.assertTrue(weapons.size() == 1 && guns.stream().map(name -> Identifier.fromNamespaceAndPath("beatjapgun", name))
                .anyMatch(id(weapons.getFirst())::equals), "One gun from the " + tier + " pool");
        var gun = weapons.getFirst();
        double remaining = (double) (gun.getMaxDamage() - gun.getDamageValue()) / gun.getMaxDamage();
        test.assertTrue(remaining >= 0.20 && remaining <= 0.40, "Captured gun has 20–40% durability");
        var ammo = drops.stream().filter(stack -> id(stack).equals(RIFLE_AMMO)).toList();
        test.assertTrue(ammo.size() == 1 && ammo.getFirst().getCount() >= 2 && ammo.getFirst().getCount() <= 6,
                "Independent ammo roll yields 2–6 rifle rounds");
        test.succeed();
    }

    @SuppressWarnings("removal")
    private static List<ItemStack> killSoldier(GameTestHelper test, SoldierTier tier, String chanceKey) {
        ModConfigSpec.DoubleValue chance = captureConfig.getValues().get(chanceKey);
        ModConfigSpec.DoubleValue ammoChance = captureConfig.getValues().get("ammo_chance");
        double oldChance = chance.get();
        double oldAmmoChance = ammoChance.get();
        var level = test.getLevel();
        var player = test.makeMockServerPlayerInLevel();
        try {
            chance.set(1.0);
            ammoChance.set(1.0);
            player.setPos(test.absoluteVec(new Vec3(1.5, 1, 2.5)));
            var soldier = test.spawnWithNoFreeWill(Beatjap.JAPANESE_SOLDIER.get(), SOLDIER);
            soldier.setSpawnUnit(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "ri_" + tier.getSerializedName()));
            test.assertTrue(soldier.getTier() == tier, "Soldier has the requested tier");
            soldier.hurtServer(level, level.damageSources().playerAttack(player), soldier.getMaxHealth() * 4);
            test.assertTrue(soldier.isDeadOrDying(), "Player lands a lethal hit");
            return level.getEntitiesOfClass(ItemEntity.class, new AABB(test.absolutePos(SOLDIER)).inflate(1))
                    .stream().map(ItemEntity::getItem).toList();
        } finally {
            chance.set(oldChance);
            ammoChance.set(oldAmmoChance);
            level.getServer().getPlayerList().remove(player);
        }
    }

    private static Identifier id(ItemStack stack) {
        return BuiltInRegistries.ITEM.getKey(stack.getItem());
    }
}
