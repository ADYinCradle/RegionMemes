package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.SoldierTier;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

final class JapaneseCaptureCheck {
    private static final BlockPos SOLDIER = new BlockPos(1, 1, 1);
    private static final Identifier RIFLE_AMMO = Identifier.fromNamespaceAndPath("beatjapgun", "rifle_ammo");
    private static final TagKey<Item> GUNS = TagKey.create(Registries.ITEM, Identifier.parse("beatjapgun:enchantable/gun"));
    private static final Identifier AMMO_SAVER = Identifier.parse("beatjapgun:ammo_saver");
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
        var guns = List.of("type_38", "type_99_rifle");
        var gun = checkCapture(test, SoldierTier.PRIVATE, guns, ItemStack.EMPTY);
        test.assertTrue(!gun.isEnchanted(), "Ordinary infantry drops an unenchanted gun");
        checkRoll(test, checkCapture(test, SoldierTier.SQUAD, guns, ItemStack.EMPTY));
        test.succeed();
    }

    static void officer(GameTestHelper test) {
        var guns = List.of("type_11_lmg", "type_96_lmg", "nambu_type14", "type_100");
        checkRoll(test, checkCapture(test, SoldierTier.COMPANY, guns, ItemStack.EMPTY));

        var registry = test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var quiet = registry.get(Identifier.parse("beatjapgun:suppressed")).orElseThrow();
        var quick = registry.get(Identifier.parse("beatjapgun:quick_hands")).orElseThrow();
        var pistol = new ItemStack(BuiltInRegistries.ITEM.getOptional(Identifier.parse("beatjapgun:nambu_type14")).orElseThrow());
        pistol.enchant(quiet, 1);
        pistol.enchant(quick, 2);
        pistol.enchant(registry.get(AMMO_SAVER).orElseThrow(), 1);
        pistol.enchant(registry.get(Identifier.parse("beatjapgun:armor_piercing")).orElseThrow(), 3);
        pistol.enchant(registry.get(Identifier.parse("beatjapgun:long_shot")).orElseThrow(), 1);
        var captured = checkCapture(test, SoldierTier.COMPANY, guns, pistol);
        var kept = captured.getTagEnchantments();
        test.assertTrue(captured.is(pistol.getItem()) && kept.size() == 2 && kept.getLevel(quiet) == 1 && kept.getLevel(quick) == 2,
                "Only the pistol's legal enchantments survive a guaranteed enchantment roll");
        test.succeed();
    }

    static void withoutGuns(GameTestHelper test) {
        test.assertTrue(!ModList.get().isLoaded("beatjapgun"), "The gun mod must be absent");
        var drops = killSoldier(test, SoldierTier.PRIVATE, ItemStack.EMPTY);
        test.assertTrue(drops.isEmpty(), "No capture drops when the configured items are missing");
        test.succeed();
    }

    private static void checkRoll(GameTestHelper test, ItemStack gun) {
        var rolled = gun.getTagEnchantments();
        test.assertTrue(rolled.size() == 1, "A fresh capture rolls exactly one enchantment");
        var enchantment = rolled.keySet().iterator().next();
        int level = rolled.getLevel(enchantment);
        test.assertTrue(enchantment.getRegisteredName().startsWith("beatjapgun:") && !enchantment.is(AMMO_SAVER)
                        && gun.supportsEnchantment(enchantment) && level >= 1 && level <= Math.min(2, enchantment.value().getMaxLevel()),
                "The enchantment is allowed on this gun at the rolled level");
    }

    private static ItemStack checkCapture(GameTestHelper test, SoldierTier tier, List<String> guns, ItemStack held) {
        var drops = killSoldier(test, tier, held);
        var weapons = drops.stream().filter(stack -> stack.is(GUNS)).toList();
        test.assertTrue(weapons.size() == 1 && guns.stream().map(name -> Identifier.fromNamespaceAndPath("beatjapgun", name))
                .anyMatch(id(weapons.getFirst())::equals), "One gun from the " + tier + " pool");
        var gun = weapons.getFirst();
        double remaining = (double) (gun.getMaxDamage() - gun.getDamageValue()) / gun.getMaxDamage();
        test.assertTrue(remaining >= 0.20 && remaining <= 0.40, "Captured gun has 20–40% durability");
        var ammo = drops.stream().filter(stack -> id(stack).equals(RIFLE_AMMO)).toList();
        test.assertTrue(ammo.size() == 1 && ammo.getFirst().getCount() >= 2 && ammo.getFirst().getCount() <= 6,
                "Independent ammo roll yields 2–6 rifle rounds");
        return gun;
    }

    @SuppressWarnings("removal")
    private static List<ItemStack> killSoldier(GameTestHelper test, SoldierTier tier, ItemStack held) {
        boolean officer = tier == SoldierTier.COMPANY;
        ModConfigSpec.DoubleValue chance = captureConfig.getValues().get(officer ? "officer_chance" : "normal_chance");
        ModConfigSpec.DoubleValue enchantChance = captureConfig.getValues().get(officer ? "officer_enchant_chance" : "squad_enchant_chance");
        ModConfigSpec.DoubleValue ammoChance = captureConfig.getValues().get("ammo_chance");
        double oldChance = chance.get();
        double oldEnchantChance = enchantChance.get();
        double oldAmmoChance = ammoChance.get();
        var level = test.getLevel();
        var player = test.makeMockServerPlayerInLevel();
        try {
            chance.set(1.0);
            enchantChance.set(1.0);
            ammoChance.set(1.0);
            player.setPos(test.absoluteVec(new Vec3(1.5, 1, 2.5)));
            var soldier = test.spawnWithNoFreeWill(Beatjap.JAPANESE_SOLDIER.get(), SOLDIER);
            soldier.setSpawnUnit(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "ri_" + tier.getSerializedName()));
            test.assertTrue(soldier.getTier() == tier, "Soldier has the requested tier");
            soldier.setItemSlot(EquipmentSlot.MAINHAND, held);
            soldier.setDropChance(EquipmentSlot.MAINHAND, 0);
            soldier.hurtServer(level, level.damageSources().playerAttack(player), soldier.getMaxHealth() * 4);
            test.assertTrue(soldier.isDeadOrDying(), "Player lands a lethal hit");
            var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(test.absolutePos(SOLDIER)).inflate(1));
            var stacks = drops.stream().map(ItemEntity::getItem).toList();
            drops.forEach(ItemEntity::discard);
            return stacks;
        } finally {
            chance.set(oldChance);
            enchantChance.set(oldEnchantChance);
            ammoChance.set(oldAmmoChance);
            level.getServer().getPlayerList().remove(player);
        }
    }

    private static Identifier id(ItemStack stack) {
        return BuiltInRegistries.ITEM.getKey(stack.getItem());
    }
}
