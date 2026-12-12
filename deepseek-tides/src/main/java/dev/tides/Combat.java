package dev.tides;

import java.util.Comparator;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingShieldBlockEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.SweepAttackEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import static dev.tides.Action.*;

/** Server-authoritative move clock. Only immutable snapshots cross to the render thread. */
@EventBusSubscriber(modid = Tides.MOD_ID)
public final class Combat {
    public static final int CHARGE_TICKS = 13;
    public record State(Action action, long start, int stamina, long counterUntil, float yaw) {
        public int age(Player p) { return (int) Math.max(0, p.level().getGameTime() - start); }
        public boolean counter(Player p) { return p.level().getGameTime() < counterUntil; }
    }

    private static final State REST = new State(IDLE, 0, 100, 0, 0);
    private static final Map<Player, State> CLIENT = new WeakHashMap<>();
    private static final Map<ServerPlayer, Fighter> SERVER = new WeakHashMap<>();

    public static boolean isSword(Player p) { return p.getMainHandItem().is(ItemTags.SWORDS); }

    public static State state(Player p) {
        if (p instanceof ServerPlayer server) {
            Fighter f = SERVER.get(server);
            return f == null ? REST : new State(f.action, f.start, f.stamina, f.counterUntil, f.yaw);
        }
        return CLIENT.getOrDefault(p, REST);
    }

    static void receive(Player p, State state) { CLIENT.put(p, state); }

    private static final class Fighter {
        Action action = IDLE;
        int stamina = 100;
        long start, regenAt, counterUntil, followUntil, lastParry = -100, lastInput = -1;
        float yaw;
        int combo;
        Input buffer;
        boolean release, hit;
        Entity striking;
        ItemStack blade = ItemStack.EMPTY;

        int age(ServerPlayer p) { return (int) (p.level().getGameTime() - start); }

        void begin(ServerPlayer p, Action next) {
            action = next;
            start = p.level().getGameTime();
            yaw = p.getYRot();
            buffer = null;
            release = hit = false;
            blade = next.hit > 0 || next == CHARGE ? p.getMainHandItem() : ItemStack.EMPTY;
            stamina -= next.cost;
            if (next != IDLE) regenAt = start + next.duration + 3;
            if (next == DODGE) {
                Vec3 dir = p.getLastClientMoveIntent();
                if (dir.horizontalDistanceSqr() < 0.01) dir = Vec3.directionFromRotation(0, yaw).scale(-1);
                yaw = (float) Math.toDegrees(Math.atan2(-dir.x, dir.z));
                push(p, yaw, 1.19, 0.105);
                sound(p, SoundEvents.PLAYER_ATTACK_SWEEP, 1.35f);
                p.level().sendParticles(ParticleTypes.CLOUD, p.getX(), p.getY() + .15, p.getZ(), 5, .25, .08, .25, .02);
            } else if (next == BREAK) {
                counterUntil = 0;
                if (shield(p)) p.getCooldowns().addCooldown(p.getUseItem(), BREAK.duration);
                sound(p, SoundEvents.SHIELD_BREAK.value(), .8f);
            } else if (next.hit > 0) {
                combo = next == LIGHT1 ? 1 : next == LIGHT2 ? 2 : 0;
                followUntil = start + next.duration + 8;
                if (next == COUNTER) counterUntil = 0;
            }
            if (next == DODGE || next == BREAK || next == CHARGE) combo = 0;
            CombatNet.publish(p, true);
        }
    }

    private static void sound(ServerPlayer p, SoundEvent sound, float pitch) {
        p.level().playSound(null, p.getX(), p.getY(), p.getZ(), sound, SoundSource.PLAYERS, .8f, pitch);
    }

    private static void push(ServerPlayer p, float yaw, double distance, double up) {
        Vec3 motion = Vec3.directionFromRotation(0, yaw).scale(distance);
        p.setDeltaMovement(motion.x, Math.max(p.getDeltaMovement().y, up), motion.z);
        p.syncVelocity = true;
    }

    private static boolean shield(Player p) {
        return p.isUsingItem() && p.getUseItem().has(DataComponents.BLOCKS_ATTACKS);
    }

    static void input(ServerPlayer p, Input input) {
        if (!p.isAlive() || p.isSpectator() || p.isPassenger() || p.isSleeping() || p.isFallFlying()) return;
        if (input != Input.DODGE && !isSword(p)) return;
        var f = SERVER.computeIfAbsent(p, ignored -> new Fighter());
        long now = p.level().getGameTime();
        if (input == Input.RELEASE) {
            if (f.action == CHARGE || f.buffer == Input.HEAVY) f.release = true;
            return;
        }
        if (now == f.lastInput) return;
        f.lastInput = now;
        int t = f.age(p);
        if (f.action != IDLE) {
            boolean cancel = input == Input.DODGE && (f.action == CHARGE || f.action.hit > 0 && t >= f.action.hit + 3);
            if (!cancel) {
                if (f.action != CHARGE && t >= f.action.duration - 5 && (f.buffer == null || input == Input.DODGE)) {
                    f.buffer = input;
                }
                return;
            }
        }
        execute(p, f, input);
    }

    private static void execute(ServerPlayer p, Fighter f, Input input) {
        long now = p.level().getGameTime();
        if (p.isPassenger() || p.isSleeping() || p.isFallFlying() || (p.isUsingItem() && !shield(p))) return;
        Action next;
        if (input == Input.DODGE) {
            if (!p.onGround() || p.isInWater() || p.isPassenger()) return;
            next = DODGE;
        } else if (!isSword(p)) return;
        else if (input == Input.HEAVY) next = now < f.counterUntil ? COUNTER : CHARGE;
        else if (f.action == DODGE) next = ROLL_CUT;
        else if (now <= f.followUntil && f.combo > 0) next = f.combo == 1 ? LIGHT2 : LIGHT3;
        else next = p.isSprinting() ? DASH : LIGHT1;
        if (f.stamina < (next == CHARGE ? HEAVY.cost : next.cost)) return;
        if (shield(p)) p.stopUsingItem();
        f.begin(p, next);
    }

    @SubscribeEvent
    public static void tick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        Fighter f = SERVER.get(p);
        if (f == null) return;
        if (!p.isAlive() || p.isSpectator()) {
            SERVER.remove(p);
            CombatNet.publish(p, true);
            return;
        }
        long now = p.level().getGameTime();
        Action a = f.action;
        int t = f.age(p);
        // Let vanilla finish damaging the shield before clearing the active hand.
        if (a == BREAK && shield(p)) p.stopUsingItem();
        if (a == CHARGE || a.hit > 0) {
            if (f.blade != p.getMainHandItem() || !isSword(p) || p.isPassenger() || p.isSleeping() || p.isFallFlying()) {
                // Swapping weapons forfeits the strike but never shortens recovery.
                f.hit = true;
                f.combo = 0;
            }
        }
        if (a == CHARGE && !f.hit) {
            if (t == CHARGE_TICKS && f.stamina >= CHARGED.cost) {
                sound(p, SoundEvents.AMETHYST_BLOCK_CHIME, 1.65f);
                p.level().sendParticles(ParticleTypes.ENCHANTED_HIT, p.getX(), p.getY() + 1.1, p.getZ(), 9, .45, .35, .45, .08);
            }
            if (f.release || t >= a.duration) {
                f.begin(p, t >= CHARGE_TICKS && f.stamina >= CHARGED.cost ? CHARGED : HEAVY);
                return;
            }
        }
        if (a.hit > 0 && !f.hit) {
            if (t == a.hit - 2 && p.onGround() && !p.isShiftKeyDown()) {
                double step = switch (a) {
                    case DASH, COUNTER, ROLL_CUT -> .62;
                    case CHARGED, LIGHT3 -> .40;
                    default -> .19;
                };
                push(p, f.yaw, step, 0);
            }
            if (t >= a.hit) {
                f.hit = true;
                if (!p.isUsingItem()) strike(p, f);
            }
        }
        if (a != IDLE && t >= a.duration) {
            Input queued = f.buffer;
            boolean released = f.release;
            if (queued != null) {
                execute(p, f, queued);
                if (f.start == now) {
                    if (f.action == CHARGE) f.release = released;
                    return;
                }
            }
            f.begin(p, IDLE);
        }
        if (f.stamina < 100 && now >= f.regenAt && (!shield(p) || now % 3 == 0)) {
            f.stamina = Math.min(100, f.stamina + (shield(p) ? 1 : 2));
            if (now % 3 == 0 || f.stamina == 100) CombatNet.publish(p, false);
        }
    }

    @SubscribeEvent
    public static void dimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) {
            SERVER.remove(p);
            CombatNet.publish(p, true);
        }
    }

    @SubscribeEvent
    public static void use(LivingEntityUseItemEvent.Start event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        Fighter f = SERVER.get(p);
        if (f == null || f.action == IDLE) return;
        if (f.action.hit > 0 && f.age(p) >= f.action.hit + 3 && event.getItem().has(DataComponents.BLOCKS_ATTACKS)) {
            f.begin(p, IDLE);
        } else event.setCanceled(true);
    }

    private static boolean managed(Entity e) {
        return e instanceof LivingEntity && !(e instanceof Player) && e.getType() != EntityTypes.ARMOR_STAND;
    }

    @SubscribeEvent
    public static void vanilla(AttackEntityEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        Fighter f = SERVER.get(p);
        if (f != null && f.striking == event.getTarget()) return;
        if (f != null && f.action != IDLE) event.setCanceled(true);
        else if (isSword(p) && managed(event.getTarget()) && !p.isPassenger() && !p.isFallFlying()) {
            event.setCanceled(true);
            input(p, Input.LIGHT);
        }
    }

    @SubscribeEvent
    public static void sweep(SweepAttackEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) {
            Fighter f = SERVER.get(p);
            if (f != null && f.striking != null) event.setSweeping(false);
        }
    }

    private static void strike(ServerPlayer p, Fighter f) {
        Action a = f.action;
        float halfArc = switch (a) {
            case DASH, COUNTER, HEAVY -> 35;
            case LIGHT3, CHARGED -> 80;
            default -> 60;
        };
        double reach = p.entityInteractionRange() + (a == HEAVY || a == CHARGED || a == COUNTER ? .55 : .15);
        Vec3 eye = p.getEyePosition();
        Vec3 front = Vec3.directionFromRotation(0, f.yaw);
        Vec3 aim = eye.add(p.getLookAngle().scale(reach));
        var targets = p.level().getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(reach), e -> {
            if (!managed(e) || !e.isAlive() || !e.isAttackable() || e.isAlliedTo(p) || p.isAlliedTo(e)
                    || e.getBoundingBox().distanceToSqr(eye) > reach * reach || !p.hasLineOfSight(e)) return false;
            Vec3 delta = e.position().subtract(p.position()).horizontal();
            if (delta.lengthSqr() > .03 && front.dot(delta.normalize()) < Math.cos(Math.toRadians(halfArc))) return false;
            return e instanceof Enemy || e instanceof Mob mob && mob.getTarget() == p
                    || e.getBoundingBox().inflate(.08).clip(eye, aim).isPresent();
        });
        targets.sort(Comparator.comparingDouble(e -> e.getBoundingBox().distanceToSqr(eye)
                + (e.getBoundingBox().inflate(.15).clip(eye, aim).isPresent() ? 0 : 16)));
        sound(p, SoundEvents.PLAYER_ATTACK_SWEEP, halfArc < 40 ? .7f : 1.05f);
        for (int i = -4; i <= 4; i++) {
            Vec3 v = Vec3.directionFromRotation(0, f.yaw + halfArc * i / 4).scale(1.85);
            p.level().sendParticles(ParticleTypes.CRIT, p.getX() + v.x, p.getY() + 1.1 + i * .06, p.getZ() + v.z, 1, 0, 0, 0, .01);
        }
        if (targets.isEmpty()) return;
        f.striking = targets.getFirst();
        try {
            // Retain the real weapon's enchantment, durability, crit, and attack events.
            p.attack(targets.getFirst());
            if (halfArc >= 60) {
                float cleave = (float) p.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE)
                        * (a == CHARGED ? 1.2f : .55f);
                for (int i = 1; i < Math.min(4, targets.size()); i++) {
                    LivingEntity other = targets.get(i);
                    if (other instanceof Enemy) other.hurtServer(p.level(), p.damageSources().playerAttack(p), cleave);
                }
            }
        } finally { f.striking = null; }
    }

    private static boolean combatDamage(DamageSource s) {
        return !s.is(DamageTypeTags.BYPASSES_INVULNERABILITY) && !s.is(DamageTypeTags.IS_FALL)
                && !s.is(DamageTypeTags.IS_FIRE) && (s.getEntity() instanceof LivingEntity || s.is(DamageTypeTags.IS_PROJECTILE));
    }

    @SubscribeEvent
    public static void incoming(LivingIncomingDamageEvent event) {
        DamageSource source = event.getSource();
        if (source.getDirectEntity() instanceof ServerPlayer attacker) {
            Fighter atk = SERVER.get(attacker);
            if (atk != null && atk.striking == event.getEntity()) {
                float scale = switch (atk.action) {
                    case LIGHT3 -> 1.55f;
                    case HEAVY -> 1.7f;
                    case CHARGED -> 2.55f;
                    case COUNTER -> 2.25f;
                    case DASH, ROLL_CUT -> 1.25f;
                    default -> 1;
                };
                event.setAmount(event.getAmount() * scale);
            }
        }
        if (!(event.getEntity() instanceof ServerPlayer p) || !combatDamage(source)) return;
        Fighter f = SERVER.computeIfAbsent(p, ignored -> new Fighter());
        int age = f.age(p);
        if (f.action == DODGE && age >= 1 && age <= 6) {
            event.setCanceled(true);
            return;
        }
        // Reward a fresh guard during vanilla shield startup. Holding the shield
        // after startup instead uses vanilla direction, durability and reductions.
        long now = p.level().getGameTime();
        if (!shield(p) || f.action != IDLE || p.getTicksUsingItem() >= 5 || now - f.lastParry < 9
                || source.is(DamageTypeTags.BYPASSES_SHIELD) || source.getSourcePosition() == null
                || source.getEntity() instanceof Player) return;
        Vec3 incoming = source.getSourcePosition().subtract(p.position()).horizontal().normalize();
        if (Vec3.directionFromRotation(0, p.getYRot()).dot(incoming) < .35) return;
        event.setCanceled(true);
        f.lastParry = now;
        f.counterUntil = now + 12;
        f.stamina = Math.min(100, f.stamina + 17);
        if (source.getEntity() instanceof WhaleEmpress boss) boss.parried();
        Vec3 spark = p.getEyePosition().add(incoming.scale(.8));
        p.level().sendParticles(ParticleTypes.ELECTRIC_SPARK, spark.x, spark.y - .25, spark.z, 15, .2, .2, .2, .12);
        sound(p, SoundEvents.ANVIL_LAND, 1.9f);
        CombatNet.publish(p, false);
    }

    @SubscribeEvent
    public static void guard(LivingShieldBlockEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer p) || !event.getBlocked() || event.getBlockedDamage() <= 0
                || !shield(p) || !combatDamage(event.getDamageSource())) return;
        Fighter f = SERVER.computeIfAbsent(p, ignored -> new Fighter());
        if (f.action == BREAK) {
            event.setBlocked(false);
            return;
        }
        int cost = Math.clamp(Math.round(2.2f * event.getBlockedDamage()), 9, 48);
        f.regenAt = p.level().getGameTime() + 15;
        f.stamina = Math.max(0, f.stamina - cost);
        if (f.stamina == 0) {
            event.setBlockedDamage(event.getBlockedDamage() * .4f);
            f.begin(p, BREAK);
        } else CombatNet.publish(p, false);
    }
}
