package dev.tides;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

public final class WhaleEmpress extends Monster {
    private static final EntityDataAccessor<Integer> PHASE =
            SynchedEntityData.defineId(WhaleEmpress.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Integer> MOVE =
            SynchedEntityData.defineId(WhaleEmpress.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Long> START =
            SynchedEntityData.defineId(WhaleEmpress.class, EntityDataSerializers.LONG);
    private static final EntityDataAccessor<Float> FACING =
            SynchedEntityData.defineId(WhaleEmpress.class, EntityDataSerializers.FLOAT);

    private final ServerBossEvent bar = new ServerBossEvent(Mth.createInsecureUUID(random), getDisplayName(),
            BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_6);
    private final List<TideBolt> bolts = new ArrayList<>();
    private final Set<UUID> dashHits = new HashSet<>();
    private final List<Vec3> rifts = new ArrayList<>();
    private Vec3 dashEnd = Vec3.ZERO;
    private Vec3 replayCenter = Vec3.ZERO;
    private Vec3 replayDirection = Vec3.ZERO;
    private Move lastAttack = Move.IDLE;
    private int practicePhase;
    private int readyAt;
    private int parryTick = -100;
    private boolean staggerPending;
    private int attacks;
    private Vec3 footwork = Vec3.ZERO;
    private int stepUntil;
    private boolean flanked;

    public WhaleEmpress(EntityType<? extends WhaleEmpress> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        setHealth(getMaxHealth());
        xpReward = 80;
        updateBar();
    }

    public static AttributeSupplier.Builder attributes() {
        return createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 520)
                .add(Attributes.ARMOR, 6)
                .add(Attributes.MOVEMENT_SPEED, 0.33)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1)
                .add(Attributes.FOLLOW_RANGE, 64)
                .add(Attributes.STEP_HEIGHT, 1)
                .add(Attributes.ATTACK_DAMAGE, 14);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder data) {
        super.defineSynchedData(data);
        data.define(PHASE, 1);
        data.define(MOVE, Move.IDLE.ordinal());
        data.define(START, 0L);
        data.define(FACING, 0F);
    }

    public int phase() { return entityData.get(PHASE); }
    public Move move() { return Move.read(entityData.get(MOVE)); }
    public float facingYaw() { return entityData.get(FACING); }

    public int moveAge() {
        return (int) Mth.clamp(level().getGameTime() - entityData.get(START), 0L, Integer.MAX_VALUE);
    }

    private Vec3 forward() {
        return Vec3.directionFromRotation(0, facingYaw());
    }

    private void face(float yaw) {
        entityData.set(FACING, yaw);
        setYRot(yaw);
        setYHeadRot(yaw);
        setYBodyRot(yaw);
    }

    private float angleTo(Vec3 point) {
        return (float) Math.toDegrees(Math.atan2(getX() - point.x, point.z - getZ()));
    }

    private void updateBar() {
        bar.setName(getDisplayName().copy().append(" · ").append(Component.translatable("phase.deepseek_tides." + phase())));
        bar.setColor(switch (phase()) {
            case 2 -> BossEvent.BossBarColor.WHITE;
            case 3 -> BossEvent.BossBarColor.PURPLE;
            default -> BossEvent.BossBarColor.BLUE;
        });
        bar.setProgress(getHealth() / getMaxHealth());
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        bar.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bar.removePlayer(player);
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        output.putInt("TideForm", phase());
        output.putInt("PracticeForm", practicePhase);
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        practicePhase = Mth.clamp(input.getIntOr("PracticeForm", 0), 0, 3);
        xpReward = practicePhase == 0 ? 80 : 0;
        entityData.set(PHASE, Mth.clamp(input.getIntOr("TideForm", 1), 1, 3));
        face(getYRot());
        updateBar();
    }

    @Override
    protected void dropCustomDeathLoot(ServerLevel level, DamageSource source, boolean killedByPlayer) {
        super.dropCustomDeathLoot(level, source, killedByPlayer);
        if (practicePhase == 0 && killedByPlayer) {
            var relic = spawnAtLocation(level, Tides.RELIC.get());
            if (relic != null) relic.setExtendedLifetime();
        }
    }

    @Override
    protected SoundEvent getDeathSound() {
        return SoundEvents.ELDER_GUARDIAN_DEATH;
    }

    @Override
    public boolean isPushable() { return false; }

    public void resetEncounter() {
        setTarget(null);
        setLastHurtByMob(null);
        setDeltaMovement(Vec3.ZERO);
        setHealth(getMaxHealth());
        damageCooldownTime = 0;
        hurtTime = 0;
        bolts.clear();
        lastAttack = Move.IDLE;
        attacks = 0;
        staggerPending = false;
        parryTick = -100;
        readyAt = tickCount + 12;
        practicePhase = 0;
        xpReward = 80;
        entityData.set(PHASE, 1);
        begin(Move.IDLE);
        updateBar();
    }

    public void practice(int phase) {
        resetEncounter();
        practicePhase = Mth.clamp(phase, 0, 3);
        if (practicePhase != 0) {
            entityData.set(PHASE, practicePhase);
            xpReward = 0;
            updateBar();
        }
    }

    /** One parry per beat, even if several players deflect the same sweep. */
    public void parried() {
        if (move() == Move.SHIFT || move() == Move.STAGGER || tickCount == parryTick) return;
        if (tickCount - parryTick <= 90) {
            staggerPending = true;
            parryTick = -100;
        } else {
            parryTick = tickCount;
        }
    }

    public void begin(Move next) {
        getNavigation().stop();
        setDeltaMovement(0, getDeltaMovement().y, 0);
        stepUntil = 0;
        flanked = false;
        entityData.set(MOVE, next.ordinal());
        entityData.set(START, level().getGameTime());
        face(getYRot());
        dashHits.clear();
        rifts.clear();
        if (next.hit > 0) {
            lastAttack = next;
            attacks++;
        }
        if (level() instanceof ServerLevel level) TideEffects.cue(level, position(), next);
    }

    private boolean eligible(ServerPlayer player) {
        return player.isAlive() && !player.isSpectator() && !player.isCreative()
                && player.level() == level() && canAttack(player) && distanceToSqr(player) < 64 * 64;
    }

    /** Alternate pressure between the front line and a distant attacker, only between moves. */
    private ServerPlayer chooseTarget(List<ServerPlayer> players) {
        ServerPlayer nearest = null;
        ServerPlayer ranged = null;
        for (ServerPlayer player : players) {
            if (!hasLineOfSight(player)) continue;
            if (nearest == null || distanceToSqr(player) < distanceToSqr(nearest)) nearest = player;
            if (ranged == null || distanceToSqr(player) > distanceToSqr(ranged)) ranged = player;
        }
        if (attacks % 3 == 2 && ranged != null && distanceToSqr(ranged) > 8 * 8) return ranged;
        if (attacks % 3 == 1 && getLastHurtByMob() instanceof ServerPlayer attacker
                && players.contains(attacker) && hasLineOfSight(attacker)) return attacker;
        return nearest;
    }

    private Move select(double range) {
        if (flanked && range <= 6.4) {
            if (phase() == 3 && lastAttack != Move.GRAVITY) return Move.GRAVITY;
            if (lastAttack != Move.CRUSH) return Move.CRUSH;
        }
        Move chase = phase() == 2 ? Move.DIVE : Move.LUNGE;
        if (range > 6.0) {
            double reach = phase() == 2 ? 23 : 15;
            if (range <= reach && lastAttack != chase
                    && (range <= 10 || lastAttack == Move.VOLLEY || random.nextFloat() < 0.68F)) return chase;
            if (phase() == 3 && lastAttack != Move.RIFT) return Move.RIFT;
            return Move.VOLLEY;
        }
        if (lastAttack == Move.CRUSH && range > 4.2 && random.nextFloat() < 0.62F) return chase;
        Move signature = switch (phase()) {
            case 1 -> Move.SWEEP;
            case 2 -> Move.WINGS;
            default -> Move.ECHO;
        };
        if (lastAttack != signature && random.nextFloat() < 0.65F) return signature;
        if (phase() == 3 && lastAttack != Move.GRAVITY) return Move.GRAVITY;
        return lastAttack == Move.CRUSH ? signature : Move.CRUSH;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        bar.setProgress(getHealth() / getMaxHealth());
        List<ServerPlayer> players = level.getPlayers(this::eligible);
        bolts.removeIf(bolt -> bolt.finished(level, this, players));
        int desired = practicePhase != 0 ? practicePhase
                : getHealth() * 3 <= getMaxHealth() ? 3 : getHealth() * 3 <= getMaxHealth() * 2 ? 2 : 1;
        if (desired > phase() && move() != Move.SHIFT) {
            entityData.set(PHASE, phase() + 1);
            staggerPending = false;
            parryTick = -100;
            updateBar();
            begin(Move.SHIFT);
        } else if (staggerPending) {
            staggerPending = false;
            begin(Move.STAGGER);
        }
        boolean finishedAttack = false;
        if (move() != Move.IDLE && moveAge() >= move().duration) {
            finishedAttack = move().hit > 0;
            begin(Move.IDLE);
            readyAt = tickCount + (phase() == 1 ? 5 : 3);
            setTarget(null);
        }
        ServerPlayer target = getTarget() instanceof ServerPlayer p && players.contains(p) ? p : null;
        if (move() == Move.IDLE) {
            if (target == null || !hasLineOfSight(target)) {
                target = chooseTarget(players);
                if (getTarget() != target) setTarget(target);
            }
            if (target == null) {
                getNavigation().stop();
                return;
            }
            if (finishedAttack) planStep(target);
            approach(target);
        } else {
            attack(level, players, target, move(), moveAge());
        }
    }

    /** Sample the opponent once, after recovery. Dodging behind still earns the entire punish window. */
    private void planStep(ServerPlayer target) {
        Vec3 offset = target.position().subtract(position()).horizontal();
        double range = offset.length();
        if (range > 8 || !onGround()) return;
        Vec3 toward = range < 0.2 ? forward() : offset.normalize();
        flanked = range < 5.5 && toward.dot(forward()) < -0.15;
        int ticks = 6 + random.nextInt(4);
        // Back away from a crowded melee, circle at sword range, or close on a retreating player.
        double advance = range < 4 ? -1.25 : range > 5.6 ? 0.9 : -0.25;
        Vec3 side = toward.yRot(random.nextBoolean() ? 1.5708F : -1.5708F);
        for (int sign : new int[] {1, -1}) {
            Vec3 step = toward.scale(advance).add(side.scale(sign)).normalize().scale(0.34);
            Vec3 path = step.scale(ticks);
            if (!level().noBlockCollision(this, getBoundingBox().expandTowards(path))) continue;
            if (level().noBlockCollision(this, getBoundingBox().move(path).move(0, -0.15, 0))) continue;
            footwork = step;
            stepUntil = tickCount + ticks;
            return;
        }
    }

    private void approach(ServerPlayer target) {
        float yaw = angleTo(target.position());
        face(Mth.approachDegrees(facingYaw(), yaw, 18));
        if (tickCount < stepUntil && onGround()) {
            setDeltaMovement(footwork.x, getDeltaMovement().y, footwork.z);
            return;
        }
        if (Math.abs(Mth.wrapDegrees(yaw - facingYaw())) > 16) {
            getNavigation().stop();
            return;
        }
        double distance = position().subtract(target.position()).horizontalDistance();
        boolean pursue = (lastAttack == Move.VOLLEY || lastAttack == Move.RIFT)
                && distance > (phase() == 2 ? 21 : 13) && moveAge() < 34;
        if (pursue || tickCount < readyAt) {
            if (distance > 4.2 && (tickCount % 8 == 0 || getNavigation().isDone())) {
                getNavigation().moveTo(target, pursue ? 1.31 : 1.05);
            }
            return;
        }
        begin(select(distance));
    }

    private void attack(ServerLevel level, List<ServerPlayer> players, ServerPlayer target, Move move, int age) {
        int lock = switch (move) {
            case DIVE, LUNGE -> move.hit - 10;
            case VOLLEY -> move.third;
            default -> move.hit - 7;
        };
        if (target != null && age < lock) {
            face(Mth.approachDegrees(facingYaw(), angleTo(target.position()), 9));
        } else {
            face(facingYaw());
        }
        switch (move) {
            case SHIFT -> {
                if (age <= 16) TideEffects.ring(level, position(), 2.5 + age * 0.24, 16 - age, phase() == 3);
            }
            case STAGGER, IDLE -> {}
            case SWEEP, WINGS, ECHO -> slash(level, players, move, age);
            case CRUSH -> {
                if (age <= move.hit) TideEffects.ring(level, position(), move.radius(), move.hit - age, false);
                if (age == move.hit) shock(level, players, position(), 0, move.radius(), 19);
            }
            case DIVE, LUNGE -> dash(level, players, target, move, age, lock);
            case VOLLEY -> volley(level, target, move, age);
            case GRAVITY -> gravity(level, players, move, age);
            case RIFT -> rift(level, players, move, age);
        }
    }

    private void slash(ServerLevel level, List<ServerPlayer> players, Move move, int age) {
        if (age > move.second) return;
        boolean second = age > move.hit;
        boolean echo = move == Move.ECHO && second;
        Vec3 center = echo ? replayCenter : position();
        Vec3 direction = echo ? replayDirection : forward();
        if (move == Move.WINGS) direction = direction.yRot((float) Math.toRadians(move.wingOffset(second)));
        int remaining = (second ? move.second : move.hit) - age;
        double radius = move.radius();
        double halfAngle = move.halfAngle();
        TideEffects.arc(level, center, direction, radius, halfAngle, remaining, echo);
        if (remaining != 0) return;
        if (move == Move.ECHO && !second) {
            replayCenter = center;
            replayDirection = direction;
        }
        TideEffects.sound(level, center, SoundEvents.PLAYER_ATTACK_SWEEP, second ? 0.66F : 0.94F);
        for (ServerPlayer player : players) {
            Vec3 relative = player.position().subtract(center).horizontal();
            if (relative.lengthSqr() > radius * radius || Math.abs(player.getY() - center.y) > 3.2) continue;
            if (relative.normalize().dot(direction) < Math.cos(Math.toRadians(halfAngle))) continue;
            strike(level, player, echo ? 17 : second ? 15 : 13);
        }
    }

    /** Advance the grounded hitbox by collision-tested steps. The head remains attackable in flight. */
    private void dash(ServerLevel level, List<ServerPlayer> players, ServerPlayer target, Move move, int age, int lock) {
        boolean dive = move == Move.DIVE;
        if (age < lock || age > move.hit + 5) return;
        double width = dive ? 3.3 : 2.6;
        if (age == lock) {
            double distance = target == null ? 8 : target.position().subtract(position()).horizontalDistance();
            dashEnd = position().add(forward().scale(Mth.clamp(distance - 1.8, 3.5, dive ? 20 : 13)));
            if (level.dimension().equals(Arena.DIMENSION)) {
                Vec3 center = new Vec3(8.5, getY(), 8.5);
                Vec3 offset = dashEnd.subtract(center);
                if (offset.lengthSqr() > 26 * 26) dashEnd = center.add(offset.normalize().scale(26));
            }
        }
        if (age < move.hit) {
            TideEffects.lane(level, position(), dashEnd, width, move.hit - age);
            if (dive) TideEffects.ring(level, dashEnd, move.radius(), move.hit - age, false);
            return;
        }
        if (age == move.hit) TideEffects.sound(level, position(), SoundEvents.TRIDENT_RIPTIDE_2.value(), 1.05F);
        Vec3 old = position();
        Vec3 step = dashEnd.subtract(old).horizontal().scale(1.0 / (move.hit + 6 - age));
        move(MoverType.SELF, step);
        boolean landing = age == move.hit + 5;
        if (landing && dive) TideEffects.burst(level, position(), move.radius());
        for (ServerPlayer player : players) {
            if (dashHits.contains(player.getUUID()) || Math.abs(player.getY() - getY()) > 3) continue;
            Vec3 travel = position().subtract(old).horizontal();
            Vec3 delta = player.position().subtract(old).horizontal();
            double t = Mth.clamp(delta.dot(travel) / Math.max(1.0e-5, travel.lengthSqr()), 0, 1);
            boolean inLane = delta.subtract(travel.scale(t)).lengthSqr() <= width * width;
            boolean inSplash = dive && landing && position().subtract(player.position()).horizontalDistanceSqr() <= move.radius() * move.radius();
            if (inLane || inSplash) {
                // Consume this hit even on a roll or block. A held overlap must never hit on the next tick.
                dashHits.add(player.getUUID());
                DamageSource source = new DamageSource(damageSources().mobAttack(this).typeHolder(), this, this, old);
                if (hasLineOfSight(player)) player.hurtServer(level, source, dive ? 18 : 16);
            }
        }
    }

    private void volley(ServerLevel level, ServerPlayer target, Move move, int age) {
        if (age > move.third || target == null) return;
        Vec3 muzzle = position().add(0, phase() == 2 ? 3.8 : 2.6, 0).add(forward().scale(2.6));
        if (age % 3 == 0) TideEffects.bolt(level, muzzle, forward());
        if (age != move.hit && age != move.second && age != move.third) return;
        if (!hasLineOfSight(target)) return;
        if (level.clip(new ClipContext(getEyePosition(), muzzle,
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this)).getType() != HitResult.Type.MISS) return;
        // A slight lead on the middle shot punishes running in a straight line.
        Vec3 aim = target.position().add(0, target.getBbHeight() * 0.55, 0);
        if (age == move.second) {
            Vec3 velocity = target.getKnownMovement().horizontal();
            double lead = Math.min(2.6, velocity.length() * aim.distanceTo(muzzle) / 1.32);
            aim = aim.add(velocity.normalize().scale(lead));
        }
        // A player crossing under the jaws has earned a safe angle. Never fire backwards.
        if (aim.subtract(muzzle).horizontal().normalize().dot(forward()) < 0.55) {
            aim = muzzle.add(forward().scale(9)).add(0, -1.5, 0);
        }
        bolts.add(new TideBolt(muzzle, aim));
        TideEffects.sound(level, muzzle, SoundEvents.BREEZE_SHOOT, 1.35F);
    }

    private void gravity(ServerLevel level, List<ServerPlayer> players, Move move, int age) {
        if (age > move.second) return;
        boolean outer = age > move.hit;
        int remaining = (outer ? move.second : move.hit) - age;
        double radius = outer ? 13 : move.radius();
        TideEffects.ring(level, position(), radius, remaining, true);
        if (outer) TideEffects.ring(level, position(), 6, remaining, true);
        if (!outer && age % 4 == 0 && remaining >= 6) {
            for (ServerPlayer player : players) {
                Vec3 pull = position().subtract(player.position()).horizontal();
                if (pull.lengthSqr() > 16 * 16 || pull.lengthSqr() < 4 * 4 || !hasLineOfSight(player)) continue;
                if (Combat.state(player).action() == Action.DODGE) continue;
                boolean guarding = player.getUseItem().has(DataComponents.BLOCKS_ATTACKS);
                player.push(pull.normalize().scale(guarding ? 0.07 : 0.18));
                player.syncVelocity = true;
            }
        }
        if (remaining == 0) shock(level, players, position(), outer ? 6 : 0, radius, outer ? 15 : 18);
    }

    private void rift(ServerLevel level, List<ServerPlayer> players, Move move, int age) {
        if (age > move.second) return;
        int remaining = (age <= move.hit ? move.hit : move.second) - age;
        if (age == move.hit - 12 || age == move.hit + 1) {
            rifts.clear();
            for (ServerPlayer player : players) {
                if (hasLineOfSight(player)) rifts.add(player.position());
            }
        }
        for (Vec3 center : rifts) {
            TideEffects.ring(level, center, move.radius(), remaining, true);
            if (remaining == 0) TideEffects.burst(level, center, move.radius());
        }
        if (remaining != 0) return;
        for (ServerPlayer player : players) {
            for (Vec3 center : rifts) {
                Vec3 delta = player.position().subtract(center);
                if (Math.abs(delta.y) < 3.5 && delta.horizontalDistanceSqr() <= move.radius() * move.radius()) {
                    strike(level, player, 15);
                    break; // Overlapping multiplayer marks form one damage zone.
                }
            }
        }
        rifts.clear();
    }

    private void shock(ServerLevel level, List<ServerPlayer> players, Vec3 center,
                       double inner, double outer, float damage) {
        TideEffects.burst(level, center, outer);
        for (ServerPlayer player : players) {
            Vec3 delta = player.position().subtract(center);
            double d2 = delta.horizontalDistanceSqr();
            if (Math.abs(delta.y) <= 3.5 && d2 >= inner * inner && d2 <= outer * outer) {
                strike(level, player, damage);
            }
        }
    }

    private void strike(ServerLevel level, ServerPlayer player, float damage) {
        if (hasLineOfSight(player)) player.hurtServer(level, damageSources().mobAttack(this), damage);
    }
}
