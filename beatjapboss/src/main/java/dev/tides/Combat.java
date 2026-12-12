package dev.tides;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/** The server starts rolls. Vanilla handles all attacks, blocking and item use. */
@EventBusSubscriber(modid = Tides.MOD_ID)
public final class Combat {
    public record State(Action action, long start, float yaw) {
        public int age(Player p) { return (int) Math.max(0, p.level().getGameTime() - start); }
    }

    private static final class Roll {
        final State state;
        boolean queued;

        Roll(State state) { this.state = state; }
    }

    private static final State REST = new State(Action.IDLE, 0, 0);
    private static final Map<Player, State> CLIENT = new WeakHashMap<>();
    private static final Map<ServerPlayer, Roll> SERVER = new WeakHashMap<>();

    public static State state(Player p) {
        if (p instanceof ServerPlayer server) {
            Roll roll = SERVER.get(server);
            return roll == null ? REST : roll.state;
        }
        return CLIENT.getOrDefault(p, REST);
    }

    static void receive(Player p, State state) {
        if (state.action() == Action.IDLE) CLIENT.remove(p);
        else CLIENT.put(p, state);
    }

    static void input(ServerPlayer p, Input input) {
        if (input != Input.DODGE || !p.isAlive() || p.isSpectator() || p.isPassenger()
                || p.isSleeping() || p.isFallFlying()) return;
        Roll roll = SERVER.get(p);
        if (roll == null) begin(p);
        else if (roll.state.age(p) >= Action.DODGE.duration - 5) roll.queued = true;
    }

    private static boolean begin(ServerPlayer p) {
        if (!p.onGround() || p.isInWater() || p.isPassenger() || p.isSleeping() || p.isFallFlying()
                || (p.isUsingItem() && !p.getUseItem().has(DataComponents.BLOCKS_ATTACKS))) return false;
        Vec3 dir = p.getLastClientMoveIntent();
        if (dir.horizontalDistanceSqr() < .01) dir = Vec3.directionFromRotation(0, p.getYRot()).scale(-1);
        float yaw = (float) Math.toDegrees(Math.atan2(-dir.x, dir.z));
        State state = new State(Action.DODGE, p.level().getGameTime(), yaw);
        SERVER.put(p, new Roll(state));
        Vec3 motion = Vec3.directionFromRotation(0, yaw).scale(1.19);
        p.setDeltaMovement(motion.x, Math.max(p.getDeltaMovement().y, .105), motion.z);
        p.syncVelocity = true;
        p.level().playSound(null, p.getX(), p.getY(), p.getZ(), SoundEvents.PLAYER_ATTACK_SWEEP,
                SoundSource.PLAYERS, .8f, 1.35f);
        p.level().sendParticles(ParticleTypes.CLOUD, p.getX(), p.getY() + .15, p.getZ(), 5, .25, .08, .25, .02);
        CombatNet.publish(p, state);
        return true;
    }

    private static void clear(ServerPlayer p) {
        if (SERVER.remove(p) != null) CombatNet.publish(p, REST);
    }

    @SubscribeEvent
    public static void tick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        Roll roll = SERVER.get(p);
        if (roll == null) return;
        if (!p.isAlive() || p.isSpectator()) {
            clear(p);
        } else if (roll.state.age(p) >= Action.DODGE.duration) {
            if (!roll.queued || !begin(p)) clear(p);
        }
    }

    @SubscribeEvent
    public static void dimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) clear(p);
    }

    @SubscribeEvent
    public static void incoming(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        Roll roll = SERVER.get(p);
        if (roll == null) return;
        int age = roll.state.age(p);
        if (age < 1 || age > 6) return;
        var source = event.getSource();
        if (!source.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && !source.is(DamageTypeTags.IS_FALL)
                && !source.is(DamageTypeTags.IS_FIRE) && (source.getEntity() instanceof LivingEntity
                || source.is(DamageTypeTags.IS_PROJECTILE))) event.setCanceled(true);
    }
}
