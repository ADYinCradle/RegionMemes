package dev.beatjap.soldier;

import com.mojang.datafixers.util.Pair;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import dev.beatjap.Beatjap;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.recruit.Recruitment;
import dev.beatjap.skill.SkillExperience;
import java.util.EnumSet;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityReference;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.MoveTowardsRestrictionGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.targeting.TargetingConditions;
import net.minecraft.world.entity.animal.golem.IronGolem;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.villager.AbstractVillager;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = Beatjap.MOD_ID)
public class FactionSoldier extends PathfinderMob {
    private static final EntityDataAccessor<String> UNIT =
            SynchedEntityData.defineId(FactionSoldier.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Optional<EntityReference<LivingEntity>>> OWNER =
            SynchedEntityData.defineId(FactionSoldier.class, EntityDataSerializers.OPTIONAL_LIVING_ENTITY_REFERENCE);
    private static final EntityDataAccessor<Optional<Component>> ORDER_NOTICE =
            SynchedEntityData.defineId(FactionSoldier.class, EntityDataSerializers.OPTIONAL_COMPONENT);
    private static final EntityDataAccessor<Byte> SUPPRESSION =
            SynchedEntityData.defineId(FactionSoldier.class, EntityDataSerializers.BYTE);
    private static final byte CLEAR = 0, LIGHT = 1, HEAVY = 2;
    private static final Codec<List<UUID>> SQUAD_ROSTER = UUIDUtil.CODEC.listOf();
    private static final Codec<EntitySpawnReason> SPAWN_REASON = Codec.STRING.comapFlatMap(name -> {
        try {
            return DataResult.success(EntitySpawnReason.valueOf(name));
        } catch (IllegalArgumentException ignored) {
            return DataResult.error(() -> "Unknown soldier spawn reason: " + name);
        }
    }, EntitySpawnReason::name);
    private final SoldierFaction faction;
    private List<UUID> squadRoster = List.of();
    private @Nullable UUID battleId;
    private @Nullable BlockPos battleTarget;
    private @Nullable UUID battleCaptive;
    private @Nullable BlockPos guardPost;
    private boolean garrison;
    private boolean crew;
    private int noticeExpires;
    private SoldierSuppressionGoal suppressionGoal;
    private long suppressionUntil;
    private boolean suppressionCrouch;
    private @Nullable EntitySpawnReason creationReason;
    private boolean recruited;
    private float playerDamage;

    public FactionSoldier(EntityType<? extends FactionSoldier> type, Level level, SoldierFaction faction) {
        super(type, level);
        this.faction = faction;
        this.xpReward = 0;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return createMobAttributes()
                .add(Attributes.MAX_HEALTH, 20.0)
                .add(Attributes.MOVEMENT_SPEED, 0.23)
                .add(Attributes.FOLLOW_RANGE, 35.0)
                .add(Attributes.ATTACK_DAMAGE, 3.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(UNIT, "");
        builder.define(OWNER, Optional.empty());
        builder.define(ORDER_NOTICE, Optional.empty());
        builder.define(SUPPRESSION, CLEAR);
    }

    @SubscribeEvent
    public static void registerSuppression(RegisterCapabilitiesEvent event) {
        var response = EntityCapability.create(Identifier.parse("beatjap:soldier_suppression"), Consumer.class, BooleanSupplier.class);
        var target = EntityCapability.create(Identifier.parse("beatjap:crew_target"), Pair.class, TargetingConditions.Selector.class);
        for (var faction : SoldierFaction.values()) {
            event.registerEntity(response, faction.soldierType(), (soldier, onDuty) ->
                    (Consumer<@Nullable Vec3>) source -> soldier.suppress(source, onDuty));
            event.registerEntity(target, faction.soldierType(), FactionSoldier::crewTarget);
        }
    }

    public boolean isHeadDown() { return entityData.get(SUPPRESSION) != CLEAR; }
    public boolean isAttackPaused() { return entityData.get(SUPPRESSION) == HEAVY; }
    public int rangedAttackIntervalMultiplier() { return entityData.get(SUPPRESSION) == LIGHT ? 2 : 1; }

    // Only heavy responses need a cover source. Duty can change while the order is active.
    private void suppress(@Nullable Vec3 source, BooleanSupplier onDuty) {
        if (source == null && isAttackPaused()) return;
        suppressionUntil = level().getGameTime() + 40;
        if (source == null) {
            entityData.set(SUPPRESSION, LIGHT);
            if (getPose() == Pose.STANDING) {
                setPose(Pose.CROUCHING);
                suppressionCrouch = true;
            }
        } else {
            endCrouch();
            suppressionGoal.takeCover(source, onDuty);
            entityData.set(SUPPRESSION, HEAVY);
        }
    }

    private void endCrouch() {
        if (suppressionCrouch && isCrouching()) setPose(Pose.STANDING);
        suppressionCrouch = false;
    }

    private void clearSuppression() {
        if (isAttackPaused()) getNavigation().stop();
        endCrouch();
        entityData.set(SUPPRESSION, CLEAR);
        suppressionUntil = 0;
    }

    @Override
    public void onRemovedFromLevel() {
        if (suppressionUntil != 0) clearSuppression();
        super.onRemovedFromLevel();
    }

    public @Nullable SoldierUnit getUnit() {
        return findUnit(parseUnitId(entityData.get(UNIT)));
    }

    /** Returns the assigned unit's tier, or null if the unit is unavailable. */
    public @Nullable SoldierTier getTier() {
        SoldierUnit unit = getUnit();
        return unit == null ? null : unit.tier();
    }

    public SoldierFaction getFaction() {
        return faction;
    }

    public @Nullable UUID getOwnerId() {
        var owner = entityData.get(OWNER).orElse(null);
        return owner == null ? null : owner.getUUID();
    }

    public void setOwner(UUID owner) {
        recruited = true;
        entityData.set(OWNER, Optional.of(EntityReference.of(owner)));
        setPersistenceRequired();
        setTarget(null);
    }

    @Nullable ServerPlayer getNearbyOwner() {
        UUID ownerId = getOwnerId();
        if (ownerId != null && level() instanceof ServerLevel level) {
            ServerPlayer owner = level.getServer().getPlayerList().getPlayer(ownerId);
            if (owner != null && owner.level() == level && owner.isAlive() && !owner.isSpectator()) {
                return owner;
            }
        }
        return null;
    }

    @Nullable BlockPos getGuardPost() {
        return guardPost;
    }

    void stationAt(BlockPos home) {
        garrison = true;
        setHomeTo(home, 12);
        setPersistenceRequired();
    }

    public boolean isGarrison() { return garrison; }

    public boolean onCrew() { return crew; }

    public boolean toggleGuardPost() {
        setPost(guardPost == null ? blockPosition().immutable() : null, false);
        return guardPost != null;
    }

    // Only an ordinary guard can take an order. A null destination recalls a live assignment.
    public @Nullable Runnable crewOrder(@Nullable BlockPos destination) {
        if (destination == null) return crew ? () -> setPost(null, false) : null;
        return guardPost != null && !crew ? () -> setPost(destination, true) : null;
    }

    private void setPost(@Nullable BlockPos post, boolean temporary) {
        guardPost = post;
        crew = temporary;
        if (crew) setTarget(null);
        getNavigation().stop();
        if (battleId != null) return;
        entityData.set(ORDER_NOTICE, Optional.of(Recruitment.text(guardPost == null ? "following" : "guarding")));
        noticeExpires = tickCount + 60;
    }

    public @Nullable Component getOrderNotice() {
        return entityData.get(ORDER_NOTICE).orElse(null);
    }

    public @Nullable EntitySpawnReason getRecruitSpawnReason() {
        return creationReason == null ? getSpawnType() : creationReason;
    }

    public void recordCreationReason(EntitySpawnReason reason) {
        if (reason != EntitySpawnReason.LOAD && reason != EntitySpawnReason.DIMENSION_TRAVEL) {
            creationReason = reason;
        }
    }

    public boolean isSquadMember() {
        return !squadRoster.isEmpty();
    }

    public @Nullable FactionSoldier getSquadLeader() {
        if (level() instanceof ServerLevel level && isSquadMember()) {
            UUID squadId = squadRoster.getFirst();
            for (UUID id : squadRoster) {
                if (level.getEntity(id) instanceof FactionSoldier soldier && soldier.isAlive()
                        && squadId.equals(soldier.getSquadId())) {
                    return soldier;
                }
            }
        }
        return null;
    }

    @Nullable UUID getSquadId() {
        return isSquadMember() ? squadRoster.getFirst() : null;
    }

    void joinSquad(List<UUID> roster) {
        squadRoster = roster;
    }

    public @Nullable UUID getBattleId() {
        return battleId;
    }

    @Nullable BlockPos getBattleTarget() {
        return battleTarget;
    }

    public void joinBattle(UUID id, BlockPos target) {
        battleId = id;
        battleTarget = target.immutable();
    }

    public boolean isBattleSapper() {
        return faction == SoldierFaction.RI && battleId != null && getOwnerId() == null
                && isSquadMember() && squadRoster.getLast().equals(getUUID());
    }

    boolean hasTakenBattleCaptive() {
        return battleCaptive != null;
    }

    void recordBattleCaptive(Villager worker) {
        battleCaptive = worker.getUUID();
    }

    @Nullable Villager findBattleCaptive(ServerLevel level) {
        return battleCaptive != null && level.getEntity(battleCaptive) instanceof Villager villager
                && villager.isAlive() && villager.getLeashHolder() == this ? villager : null;
    }

    public void releaseBattleCaptive(ServerLevel level) {
        if (battleCaptive == null || !(level.getEntity(battleCaptive) instanceof Villager villager)) return;
        if (villager.getLeashHolder() == this) {
            villager.removeLeash();
        } else if (villager.getLeashData() != null && villager.getLeashData().delayedLeashInfo != null
                && villager.getLeashData().delayedLeashInfo.left().filter(getUUID()::equals).isPresent()) {
            villager.setLeashData(null);
        }
    }

    public void setSpawnUnit(Identifier unit) {
        entityData.set(UNIT, unit.toString());
    }

    private @Nullable SoldierUnit findUnit(@Nullable Identifier id) {
        if (id == null) {
            return null;
        }
        var registry = registryAccess().lookup(SoldierUnit.REGISTRY).orElse(null);
        SoldierUnit unit = registry == null ? null : registry.getValue(id);
        return unit != null && unit.faction() == faction ? unit : null;
    }

    @Override
    protected Component getTypeName() {
        Identifier id = parseUnitId(entityData.get(UNIT));
        return findUnit(id) != null ? Component.translatable("entity." + Beatjap.MOD_ID + "." + id.getPath())
                : super.getTypeName();
    }

    @Override
    public @Nullable SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty,
            EntitySpawnReason reason, @Nullable SpawnGroupData groupData) {
        setUnitOrRandom(entityData.get(UNIT));
        return super.finalizeSpawn(level, difficulty, reason, groupData);
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        super.addAdditionalSaveData(output);
        String unit = entityData.get(UNIT);
        if (!unit.isEmpty()) {
            output.putString("unit", unit);
        }
        if (isSquadMember()) {
            output.store("squad_roster", SQUAD_ROSTER, squadRoster);
        }
        if (battleId != null && battleTarget != null) {
            output.store("battle_id", UUIDUtil.CODEC, battleId);
            output.store("battle_target", BlockPos.CODEC, battleTarget);
            output.storeNullable("battle_captive", UUIDUtil.CODEC, battleCaptive);
        }
        UUID owner = getOwnerId();
        if (owner != null) {
            output.store("owner", UUIDUtil.CODEC, owner);
        }
        if (recruited) output.putBoolean("recruited", true);
        if (garrison) output.putBoolean("rural_garrison", true);
        if (playerDamage > 0) output.putFloat("player_damage", playerDamage);
        if (guardPost != null && !crew) {
            output.store("guard_post", BlockPos.CODEC, guardPost);
        }
        if (creationReason != null && creationReason != getSpawnType()) {
            output.store("recruit_spawn_reason", SPAWN_REASON, creationReason);
        }
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        setUnitOrRandom(input.getStringOr("unit", ""));
        squadRoster = input.read("squad_roster", SQUAD_ROSTER).filter(roster -> roster.contains(getUUID())).orElse(List.of());
        battleId = input.read("battle_id", UUIDUtil.CODEC).orElse(null);
        battleTarget = input.read("battle_target", BlockPos.CODEC).orElse(null);
        battleCaptive = input.read("battle_captive", UUIDUtil.CODEC).orElse(null);
        entityData.set(OWNER, input.read("owner", UUIDUtil.CODEC).map(EntityReference::of));
        recruited = getOwnerId() != null || input.getBooleanOr("recruited", false);
        garrison = input.getBooleanOr("rural_garrison", false) && hasHome() && !recruited && !isSquadMember() && battleId == null;
        playerDamage = input.getFloatOr("player_damage", 0);
        crew = false;
        guardPost = getOwnerId() == null ? null : input.read("guard_post", BlockPos.CODEC).orElse(null);
        if (creationReason == null) {
            creationReason = input.read("recruit_spawn_reason", SPAWN_REASON).orElse(null);
        }
    }

    private void setUnitOrRandom(String value) {
        Identifier id = parseUnitId(value);
        if (id != null && findUnit(id) == null) {
            id = SoldierUnit.resolveAlias(registryAccess(), faction, id);
        }
        if (id == null) {
            id = SoldierUnit.randomId(registryAccess(), faction, getRandom());
        }
        entityData.set(UNIT, id == null ? "" : id.toString());
    }

    private static @Nullable Identifier parseUnitId(String value) {
        return value.isEmpty() ? null : Identifier.tryParse(value);
    }

    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        suppressionGoal = new SoldierSuppressionGoal(this);
        this.goalSelector.addGoal(0, suppressionGoal);
        this.goalSelector.addGoal(1, new RecruitMovementGoal(this));
        this.goalSelector.addGoal(1, new BattleSapperGoal(this));
        this.goalSelector.addGoal(1, new BattlePostGoal());
        this.goalSelector.addGoal(1, new MoveTowardsRestrictionGoal(this, 1.0) {
            @Override public boolean canUse() { return garrison && super.canUse(); }
        });
        this.registerAttackGoals();
        this.goalSelector.addGoal(6, new SquadMarchGoal(this));
        this.goalSelector.addGoal(7, new WaterAvoidingRandomStrollGoal(this, 1.0) {
            @Override
            public boolean canUse() {
                FactionSoldier leader = getSquadLeader();
                return getOwnerId() == null && (leader == null || leader == FactionSoldier.this) && super.canUse();
            }
        });
        this.goalSelector.addGoal(8, new LookAtPlayerGoal(this, Player.class, 8.0F));
        this.goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        this.registerTargetGoals();
    }

    private final class BattlePostGoal extends Goal {
        private Pair<BlockPos, Runnable> order;
        private int pathDelay;

        BattlePostGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override public boolean canUse() {
            if (battleId == null) return false;
            if (crew) return true; // Resume the same order after suppression.
            order = JapaneseBattles.dutyOrder((ServerLevel) level(), FactionSoldier.this);
            return order != null;
        }

        @Override public void start() {
            pathDelay = 0;
            if (crew) return;
            setPost(order.getFirst(), true);
            order.getSecond().run();
            order = null;
        }

        @Override public boolean canContinueToUse() { return crew; }

        @Override public void tick() {
            if (guardPost.equals(blockPosition()) || --pathDelay > 0) return;
            pathDelay = adjustedTickDelay(10);
            getNavigation().moveTo(guardPost.getX() + .5, guardPost.getY(), guardPost.getZ() + .5, 0, 1.0);
        }
    }

    protected void registerAttackGoals() {
        this.goalSelector.addGoal(2, new SoldierSpearGoal(this));
        this.goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.0, false));
    }

    protected void registerTargetGoals() {
        this.targetSelector.addGoal(0, new RecruitOwnerTargetGoal(this, true));
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this) {
            @Override
            protected void alertOther(Mob ally, LivingEntity attacker) {
                if (ally instanceof FactionSoldier soldier && soldier.faction == faction && soldier.canAttack(attacker)) {
                    super.alertOther(ally, attacker);
                }
            }
        }.setAlertOthers());
        this.targetSelector.addGoal(2, new RecruitOwnerTargetGoal(this, false));
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, FactionSoldier.class, true));
        if (this instanceof Enemy) {
            this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true) {
                @Override
                public boolean canUse() {
                    return getOwnerId() == null && super.canUse();
                }
            });
            this.targetSelector.addGoal(4, new NearestAttackableTargetGoal<>(this, IronGolem.class, true) {
                @Override
                public boolean canUse() {
                    return !garrison && getOwnerId() == null && super.canUse();
                }
            });
        }
        this.targetSelector.addGoal(5, new NearestAttackableTargetGoal<>(this, AbstractVillager.class, true) {
            @Override
            public boolean canUse() {
                return isSquadMember() && super.canUse();
            }
        });
    }

    @Override
    public boolean canAttack(LivingEntity target) {
        return !crew && validTarget(target);
    }

    // Keep the ordinary attack goals idle while the station reads the guard's targets.
    private @Nullable Pair<LivingEntity, Integer> crewTarget(TargetingConditions.Selector hostile) {
        if (!crew || isAttackPaused() || !(level() instanceof ServerLevel level)) return null;
        var sight = TargetingConditions.forNonCombat().range(getAttributeValue(Attributes.FOLLOW_RANGE))
                .selector((target, world) -> validTarget(target) && hostile.test(target, world));
        var owner = getNearbyOwner();
        var defense = owner == null ? null : owner.getLastHurtByMob();
        var assist = owner == null ? null : owner.getLastHurtMob();
        for (var target : new LivingEntity[]{defense, getLastHurtByMob(), assist}) {
            if (target != null && target.level() == level && sight.test(level, this, target))
                return Pair.of(target, rangedAttackIntervalMultiplier());
        }
        var nearest = level.getNearestEntity(FactionSoldier.class, sight, this, getX(), getEyeY(), getZ(),
                new AABB(guardPost).inflate(RecruitMovementGoal.GUARD_RADIUS));
        return nearest == null ? null : Pair.of(nearest, rangedAttackIntervalMultiplier());
    }

    private boolean validTarget(LivingEntity target) {
        if (garrison && (isVillageResident(target) || !isWithinHome(target.position()))) return false;
        boolean owned = getOwnerId() != null;
        return (!owned || !isAlliedTo(target) && (guardPost == null
                        || guardPost.closerToCenterThan(target.position(), RecruitMovementGoal.GUARD_RADIUS)))
                && (faction != SoldierFaction.RI || battleId == null || !BattleSapperGoal.isArsenalWorker(target))
                && (!(target instanceof AbstractVillager) || owned || isSquadMember())
                && (!(target instanceof FactionSoldier soldier) || getCombatFaction().isEnemyOf(soldier.getCombatFaction()))
                && super.canAttack(target)
                && (!(target instanceof ServerPlayer player) || canAttackPassHolder(player));
    }

    private static boolean isVillageResident(Entity entity) {
        return entity instanceof AbstractVillager || entity instanceof IronGolem;
    }

    // Golems can assign an Enemy on collision without running their normal target selector.
    @SubscribeEvent
    public static void protectGarrison(LivingChangeTargetEvent event) {
        if (event.getEntity() instanceof IronGolem && event.getNewAboutToBeSetTarget() instanceof FactionSoldier soldier
                && soldier.garrison) event.setCanceled(true);
    }

    @SubscribeEvent
    public static void protectResidents(LivingIncomingDamageEvent event) {
        if (event.getSource().getEntity() instanceof FactionSoldier soldier && soldier.garrison
                && isVillageResident(event.getEntity())) event.setCanceled(true);
    }

    private boolean canAttackPassHolder(ServerPlayer player) {
        UUID patrol = getPatrolId();
        return patrol == null || PatrolPasses.passSlot(player) < 0 || PatrolPasses.get(player.level()).distrusts(patrol, player);
    }

    private @Nullable UUID getPatrolId() {
        return faction == SoldierFaction.RI && battleId == null ? getSquadId() : null;
    }

    @Override
    protected void customServerAiStep(ServerLevel level) {
        super.customServerAiStep(level);
        UUID patrol = getPatrolId();
        if (patrol == null || (level.getGameTime() + getId()) % 10 != 0) {
            return;
        }
        var sight = TargetingConditions.forNonCombat().range(getAttributeValue(Attributes.FOLLOW_RANGE));
        for (var player : level.players()) {
            if (super.canAttack(player) && !isAlliedTo(player) && sight.test(level, this, player)) {
                PatrolPasses.get(level).see(patrol, player);
            }
        }
    }

    @Override
    public boolean hurtServer(ServerLevel level, DamageSource source, float amount) {
        float before = getHealth();
        boolean hurt = super.hurtServer(level, source, amount);
        if (hurt && source.getEntity() instanceof ServerPlayer player) {
            float lost = before - getHealth();
            if (!recruited && lost > 0) {
                playerDamage = SkillExperience.recordHit(player, this, source, playerDamage, lost, dead);
            }
            UUID patrol = getPatrolId();
            if (patrol != null) PatrolPasses.get(level).provoke(patrol, player);
        }
        return hurt;
    }

    @Override
    protected boolean considersEntityAsAlly(Entity entity) {
        if (garrison && isVillageResident(entity)) return true;
        UUID owner = getOwnerId();
        if (owner != null && (owner.equals(entity.getUUID())
                || entity instanceof Player player && PlayerRecruitData.faction(player) == getCombatFaction())) {
            return true;
        }
        if (entity instanceof FactionSoldier soldier && (owner != null || crew && battleId != null)
                && !getCombatFaction().isEnemyOf(soldier.getCombatFaction())) {
            return true;
        }
        return super.considersEntityAsAlly(entity);
    }

    public SoldierFaction getCombatFaction() {
        UUID owner = getOwnerId();
        return owner != null && level() instanceof ServerLevel level
                ? PlayerRecruitData.ownerFaction(level, owner, faction) : faction;
    }

    @Override
    public void setTarget(@Nullable LivingEntity target) {
        super.setTarget(crew || target != null && (garrison || getOwnerId() != null) && !validTarget(target) ? null : target);
    }

    @Override
    public void tick() {
        if (level() instanceof ServerLevel) {
            if (noticeExpires != 0 && tickCount >= noticeExpires) {
                entityData.set(ORDER_NOTICE, Optional.empty());
                noticeExpires = 0;
            }
            if ((garrison || getOwnerId() != null) && getTarget() != null && !canAttack(getTarget())) {
                setTarget(null);
                getNavigation().stop();
            }
        }
        super.tick();
        // Suppression is resolved after the level tick, so include the last affected AI tick.
        if (suppressionUntil != 0 && level().getGameTime() >= suppressionUntil) clearSuppression();
    }

    @Override
    public void checkDespawn() {
        if (getOwnerId() != null) {
            return;
        }
        if (isSquadMember() && level() instanceof ServerLevel level && (level.getGameTime() + getId()) % 20 == 0) {
            boolean despawn = battleId != null ? !JapaneseBattles.isActiveMember(level, this)
                    : !hasCustomName() && !SoldierSquads.hasPlayerNearby(level, position());
            if (despawn) {
                discard();
                return;
            }
        }
        super.checkDespawn();
    }

    @Override
    public boolean canUsePortal(boolean allowPassengers) {
        return !garrison && battleId == null && guardPost == null && super.canUsePortal(allowPassengers);
    }

    @Override
    public boolean removeWhenFarAway(double distanceSquared) {
        return false;
    }
}
