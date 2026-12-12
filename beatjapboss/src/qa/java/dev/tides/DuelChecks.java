package dev.tides;

import com.mojang.authlib.GameProfile;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = Tides.MOD_ID)
public final class DuelChecks {
    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.fromNamespaceAndPath(Tides.NAMESPACE, "duel"),
                () -> DuelChecks::verify);
    }

    private static FakePlayer fighter(GameTestHelper test, String name) {
        var p = new FakePlayer(test.getLevel(), new GameProfile(UUID.randomUUID(), name));
        p.setGameMode(GameType.SURVIVAL);
        p.setPermanentlyInvulnerable(false);
        p.setInvulnerableTime(0);
        p.connection.markClientLoaded();
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_SWORD));
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
        return p;
    }

    private static void tick(FakePlayer p, Vec3 home, float yaw) {
        // FakePlayer.tick() is empty. Drive the normal player tick exactly once per test tick.
        p.snapTo(home, yaw, 0);
        p.setYHeadRot(yaw);
        p.setDeltaMovement(Vec3.ZERO);
        p.setOnGround(true);
        p.doTick();
    }

    /** Each queued roll starts immediately after the previous one. */
    private static void continuous(GameTestHelper test, FakePlayer p, int elapsed) {
        if (elapsed < 0) return;
        if (elapsed == 0) Combat.input(p, Input.DODGE);
        Combat.State state = Combat.state(p);
        int length = Action.DODGE.duration;
        if (elapsed >= length * 6) {
            test.assertTrue(state.action() == Action.IDLE, "No recovery after final roll");
            return;
        }
        test.assertTrue(state.action() == Action.DODGE && state.age(p) == elapsed % length,
                "Interrupted roll at tick " + elapsed);
        if (elapsed % length == length - 4 && elapsed / length < 5) Combat.input(p, Input.DODGE);
    }

    private static void equip(FakePlayer p) {
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.DIAMOND_HELMET));
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.DIAMOND_CHESTPLATE));
        p.setItemSlot(EquipmentSlot.LEGS, new ItemStack(Items.DIAMOND_LEGGINGS));
        p.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.DIAMOND_BOOTS));
        p.addEffect(new MobEffectInstance(MobEffects.STRENGTH, MobEffectInstance.INFINITE_DURATION, 2));
        p.addEffect(new MobEffectInstance(MobEffects.REGENERATION, MobEffectInstance.INFINITE_DURATION, 0));
        p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, MobEffectInstance.INFINITE_DURATION, 0));
    }

    private static void verify(GameTestHelper test) {
        var level = test.getLevel();
        TestCourt.prepare(test);
        var dummy = test.spawn(EntityTypes.HUSK, 2, 1, 1);
        dummy.setNoAi(true);
        dummy.getAttribute(Attributes.MAX_HEALTH).setBaseValue(250);
        dummy.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
        dummy.setHealth(250);
        var p = fighter(test, "Duellist");
        var runner = fighter(test, "Runner");
        var home = Vec3.atBottomCenterOf(test.absolutePos(new BlockPos(2, 1, 4)));
        var strike = level.damageSources().mobAttack(dummy);
        var frame = new Object() { int n; float hp; };
        test.onEachTick(() -> {
            tick(p, home, 180);
            tick(runner, home, 0); // Face away from the damage dummy.
            continuous(test, runner, ++frame.n - 10);
            Combat.State s = Combat.state(p);
            switch (frame.n) {
                case 20 -> {
                    test.assertTrue(p.getAttackStrengthScale(0) == 1, "Sword not ready");
                    p.attack(dummy);
                    test.assertTrue(dummy.getHealth() < 250 && p.getAttackStrengthScale(0) == 0,
                            "Vanilla sword hit or cooldown missing");
                    frame.hp = dummy.getHealth();
                }
                case 35 -> {
                    test.assertTrue(dummy.getHealth() == frame.hp && s.action() == Action.IDLE,
                            "Unexpected delayed strike");
                    equip(p);
                }
                case 50 -> {
                    test.assertTrue(p.getArmorValue() == 20 && p.getAttributeValue(Attributes.ATTACK_DAMAGE) == 16,
                            "Diamond armour or Strength III value changed");
                    test.assertTrue(p.getEffect(MobEffects.REGENERATION).isInfiniteDuration()
                            && p.getEffect(MobEffects.RESISTANCE).isInfiniteDuration()
                            && p.getEffect(MobEffects.STRENGTH).isInfiniteDuration(), "Buffs expired");
                    p.attack(dummy);
                    test.assertTrue(frame.hp - dummy.getHealth() > 250 - frame.hp, "Strength did not increase damage");
                }
                case 58 -> {
                    Combat.input(p, Input.DODGE);
                    test.assertTrue(Combat.state(p).action() == Action.DODGE && p.getDeltaMovement().z > 1, "Backstep");
                }
                case 59, 64 -> {
                    test.assertFalse(p.hurtServer(level, strike, 8), "Roll did not evade melee");
                }
                case 60 -> test.assertTrue(p.hurtServer(level, level.damageSources().fall(), 2), "Roll evaded a fall");
                case 65 -> {
                    p.damageCooldownTime = 0;
                    test.assertTrue(p.hurtServer(level, strike, 3), "Protection lasted beyond the sixth tick");
                }
                case 80 -> {
                    p.startUsingItem(InteractionHand.OFF_HAND);
                    p.damageCooldownTime = 0;
                    p.setHealth(20);
                    test.assertTrue(p.hurtServer(level, strike, 12) && p.getHealth() < 20,
                            "An early shield still granted a custom parry");
                    test.assertTrue(p.getHealth() > 16, "Diamond armour and Resistance I did not mitigate damage");
                }
                case 88, 99, 110, 121 -> {
                    p.damageCooldownTime = 0;
                    p.setHealth(20);
                    int damage = p.getOffhandItem().getDamageValue();
                    p.hurtServer(level, strike, 17);
                    test.assertTrue(p.getHealth() == 20 && p.isBlocking(), "Held guard interrupted");
                    test.assertTrue(p.getOffhandItem().getDamageValue() > damage, "Shield durability was bypassed");
                }
                case 122 -> {
                    test.assertTrue(p.isBlocking() && !p.getCooldowns().isOnCooldown(p.getOffhandItem()), "Shield lockout");
                    dummy.discard();
                    test.succeed();
                }
            }
        });
    }
}
