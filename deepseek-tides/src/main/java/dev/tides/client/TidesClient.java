package dev.tides.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.tides.Action;
import dev.tides.Combat;
import dev.tides.CombatNet;
import dev.tides.Input;
import dev.tides.Tides;
import dev.tides.WhaleEmpress;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.MovementInputUpdateEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;

import java.util.Comparator;

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class TidesClient {
    static final KeyMapping HEAVY = key("heavy", InputConstants.KEY_V);
    private static final KeyMapping DODGE = key("dodge", InputConstants.KEY_LALT);
    private static final KeyMapping LOCK = key("lock", InputConstants.KEY_Z);
    private static final KeyMapping CYCLE = key("cycle", InputConstants.KEY_X);
    private static final int ACQUIRE = 32, RETAIN = 40;
    private static LivingEntity locked;
    private static Player owner;
    private static int occluded;
    private static boolean charging, blockHeld, light;
    private static float shoulder, oldShoulder, focalDistance, oldFocalDistance;

    private static KeyMapping key(String name, int code) {
        return new KeyMapping("key." + Tides.MOD_ID + "." + name, code, KeyMapping.Category.GAMEPLAY);
    }

    @SubscribeEvent
    public static void keys(RegisterKeyMappingsEvent event) {
        event.register(HEAVY);
        event.register(DODGE);
        event.register(LOCK);
        event.register(CYCLE);
    }

    private static boolean active(Minecraft client) {
        var player = client.player;
        return player != null && player.isAlive() && !player.isSpectator() && !player.isSleeping()
                && client.gui.screen() == null && client.gui.overlay() == null && !client.isPaused();
    }

    private static boolean canFight(Player player) {
        return !player.isPassenger() && !player.isFallFlying();
    }

    private static boolean guardLocked(Player player) {
        var state = Combat.state(player);
        var action = state.action();
        int age = state.age(player);
        return action != Action.IDLE && age < action.duration && (action.hit == 0 || age < action.hit + 3);
    }

    @SubscribeEvent
    public static void guard(InputEvent.InteractionKeyMappingTriggered event) {
        if (!event.isUseItem()) return;
        var player = Minecraft.getInstance().player;
        // A rejected shield use would otherwise look successful until the button was released.
        if (player != null && player.getItemInHand(event.getHand()).has(DataComponents.BLOCKS_ATTACKS)
                && guardLocked(player)) {
            event.setSwingHand(false);
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void attack(InputEvent.InteractionKeyMappingTriggered event) {
        if (!event.isAttack()) return;
        var client = Minecraft.getInstance();
        if (!active(client) || !canFight(client.player) || !Combat.isSword(client.player)) return;
        if (client.hitResult instanceof EntityHitResult hit &&
                (!(hit.getEntity() instanceof LivingEntity) || hit.getEntity() instanceof Player ||
                        hit.getEntity() instanceof ArmorStand)) return;
        boolean block = client.hitResult != null && client.hitResult.getType() == HitResult.Type.BLOCK;
        if (block && !canSeeTarget()) return;
        event.setSwingHand(false);
        event.setCanceled(true);
        // Vanilla also calls this event every mining tick. Only a fresh press queues a strike.
        if (!block || !blockHeld) light = true;
        blockHeld = true;
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        var client = Minecraft.getInstance();
        var player = client.player;
        if (owner != player || player == null || !player.isAlive() || player.isSpectator()) {
            owner = player;
            locked = null;
            charging = blockHeld = light = false;
            shoulder = oldShoulder = 0;
        }
        boolean playing = active(client);
        boolean fighting = playing && canFight(player);
        boolean sword = fighting && Combat.isSword(player);
        if (fighting && player.isUsingItem() && player.getUseItem().has(DataComponents.BLOCKS_ATTACKS)
                && guardLocked(player)) player.stopUsingItem();
        // Post runs after vanilla sends the current movement keys and facing to the server.
        while (LOCK.consumeClick()) if (playing) toggleLock();
        while (CYCLE.consumeClick()) if (playing) choose(true);
        while (DODGE.consumeClick()) if (fighting) CombatNet.send(Input.DODGE);
        while (HEAVY.consumeClick()) {
            if (sword && !charging) {
                CombatNet.send(Input.HEAVY);
                charging = true;
            }
        }
        if (charging && (!sword || !HEAVY.isDown())) {
            CombatNet.send(Input.RELEASE);
            charging = false;
        }
        if (sword && light) CombatNet.send(Input.LIGHT);
        light = false;
        if (!playing || !client.options.keyAttack.isDown()) blockHeld = false;
        if (client.options.getCameraType() != CameraType.THIRD_PERSON_BACK || player == null || !canFight(player)) {
            shoulder = oldShoulder = 0;
        } else if (!client.isPaused()) {
            oldShoulder = shoulder;
            oldFocalDistance = focalDistance;
            if (target() != null) {
                float distance = Mth.clamp(player.distanceTo(locked) * .74F, 2, 14);
                if (shoulder == 0) oldFocalDistance = focalDistance = distance;
                focalDistance = Mth.approach(focalDistance, distance, .75F);
            }
            shoulder = Mth.approach(shoulder, locked == null ? 0 : 1, .2F);
        }
    }

    public static float shoulder(float partial) {
        float t = Mth.lerp(partial, oldShoulder, shoulder);
        return t * t * (3 - 2 * t);
    }

    public static float focalDistance(float partial) {
        return Mth.lerp(partial, oldFocalDistance, focalDistance);
    }

    public static LivingEntity target() {
        var player = Minecraft.getInstance().player;
        if (locked != null && (player == null || player != owner || !player.isAlive() || player.isSpectator()
                || locked.level() != player.level() || !locked.isAlive() || locked.isRemoved())) locked = null;
        return locked;
    }

    static boolean canSeeTarget() {
        return target() != null && occluded == 0;
    }

    public static void toggleLock() {
        if (target() != null) locked = null;
        else choose(false);
    }

    private static boolean hostile(Player player, LivingEntity mob) {
        return (mob instanceof Enemy || mob instanceof WhaleEmpress) && mob.isAlive() && !mob.isRemoved()
                && mob.isAttackable() && !mob.isInvisibleTo(player) && !player.isAlliedTo(mob)
                && mob.level() == player.level();
    }

    static Vec3 focus(LivingEntity target, float partial) {
        return target.getPosition(partial).add(0, target.getBbHeight() * .64, 0);
    }

    private static void choose(boolean cycle) {
        var player = Minecraft.getInstance().player;
        if (player == null || player.isSpectator() || !player.isAlive()) return;
        var eye = player.getEyePosition();
        var aim = player.getLookAngle();
        var candidates = player.level().getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(ACQUIRE),
                mob -> hostile(player, mob) && player.distanceToSqr(mob) <= ACQUIRE * ACQUIRE
                        && aim.dot(focus(mob, 1).subtract(eye).normalize()) > .25 && player.hasLineOfSight(mob));
        if (candidates.isEmpty()) {
            if (locked == null) player.sendOverlayMessage(Component.translatable("hud.deepseek_tides.no_target"));
            return;
        }
        if (cycle && locked != null) {
            // Stable ID order lets successive taps reach a third enemy even after the view turns.
            candidates.sort(Comparator.comparingInt(LivingEntity::getId));
            locked = candidates.get((candidates.indexOf(locked) + 1) % candidates.size());
        } else {
            locked = candidates.stream().min(Comparator.comparingDouble(mob ->
                    1 - aim.dot(focus(mob, 1).subtract(eye).normalize()) + player.distanceTo(mob) * .005)).orElseThrow();
        }
        owner = player;
        occluded = 0;
    }

    @SubscribeEvent
    public static void steer(MovementInputUpdateEvent event) {
        if (locked == null) return;
        var client = Minecraft.getInstance();
        var player = client.player;
        if (event.getEntity() != player || !active(client)) return;
        if (!hostile(player, locked) || player.distanceToSqr(locked) > RETAIN * RETAIN) {
            locked = null;
            return;
        }
        if (!player.hasLineOfSight(locked)) {
            if (++occluded >= 10) locked = null;
            return;
        }
        occluded = 0;
        var delta = focus(locked, 1).subtract(player.getEyePosition());
        double horizontal = delta.horizontalDistance();
        if (horizontal < .20) return;
        float yaw = (float) Math.toDegrees(Math.atan2(-delta.x, delta.z));
        float pitch = (float) -Math.toDegrees(Math.atan2(delta.y, Math.max(horizontal, 1.3)));
        player.setYRot(steerAngle(player.getYRot(), yaw, 18));
        player.setXRot(steerAngle(player.getXRot(), Mth.clamp(pitch, -64, 64), 10));
    }

    private static float steerAngle(float current, float goal, float limit) {
        return current + Mth.clamp(Mth.wrapDegrees(goal - current) * .57F, -limit, limit);
    }
}
