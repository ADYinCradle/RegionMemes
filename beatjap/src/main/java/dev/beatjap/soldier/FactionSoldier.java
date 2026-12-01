package dev.beatjap.soldier;

import com.mojang.serialization.Codec;
import dev.beatjap.Beatjap;
import dev.beatjap.battle.JapaneseBattles;
import java.util.List;
import java.util.UUID;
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
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.targeting.TargetingConditions;
import net.minecraft.world.entity.animal.golem.IronGolem;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.villager.AbstractVillager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

public class FactionSoldier extends PathfinderMob {
    private static final EntityDataAccessor<String> UNIT =
            SynchedEntityData.defineId(FactionSoldier.class, EntityDataSerializers.STRING);
    private static final Codec<List<UUID>> SQUAD_ROSTER = UUIDUtil.CODEC.listOf();
    private final SoldierFaction faction;
    private List<UUID> squadRoster = List.of();
    private @Nullable UUID battleId;
    private @Nullable BlockPos battleTarget;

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
    }

    public @Nullable SoldierUnit getUnit() {
        return findUnit(parseUnitId(entityData.get(UNIT)));
    }

    /** Returns the assigned unit's tier, or null if the unit is unavailable. */
    public @Nullable SoldierTier getTier() {
        SoldierUnit unit = getUnit();
        return unit == null ? null : unit.tier();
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

    void setSpawnUnit(Identifier unit) {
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
        }
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        setUnitOrRandom(input.getStringOr("unit", ""));
        squadRoster = input.read("squad_roster", SQUAD_ROSTER).filter(roster -> roster.contains(getUUID())).orElse(List.of());
        battleId = input.read("battle_id", UUIDUtil.CODEC).orElse(null);
        battleTarget = input.read("battle_target", BlockPos.CODEC).orElse(null);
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
        this.registerAttackGoals();
        this.goalSelector.addGoal(6, new SquadMarchGoal(this));
        this.goalSelector.addGoal(7, new WaterAvoidingRandomStrollGoal(this, 1.0) {
            @Override
            public boolean canUse() {
                FactionSoldier leader = getSquadLeader();
                return (leader == null || leader == FactionSoldier.this) && super.canUse();
            }
        });
        this.goalSelector.addGoal(8, new LookAtPlayerGoal(this, Player.class, 8.0F));
        this.goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        this.registerTargetGoals();
    }

    protected void registerAttackGoals() {
        this.goalSelector.addGoal(2, new SoldierSpearGoal(this));
        this.goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.0, false));
    }

    protected void registerTargetGoals() {
        this.targetSelector.addGoal(1, new HurtByTargetGoal(this) {
            @Override
            protected void alertOther(Mob ally, LivingEntity attacker) {
                if (ally instanceof FactionSoldier soldier && soldier.faction == faction && soldier.canAttack(attacker)) {
                    super.alertOther(ally, attacker);
                }
            }
        }.setAlertOthers());
        this.targetSelector.addGoal(3, new NearestAttackableTargetGoal<>(this, FactionSoldier.class, true));
        if (this instanceof Enemy) {
            this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
            this.targetSelector.addGoal(4, new NearestAttackableTargetGoal<>(this, IronGolem.class, true));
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
        return (!(target instanceof AbstractVillager) || isSquadMember())
                && (!(target instanceof FactionSoldier soldier) || faction.isEnemyOf(soldier.faction))
                && super.canAttack(target)
                && (!(target instanceof ServerPlayer player) || canAttackPassHolder(player));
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
        boolean hurt = super.hurtServer(level, source, amount);
        UUID patrol = getPatrolId();
        if (hurt && patrol != null && source.getEntity() instanceof ServerPlayer player) {
            PatrolPasses.get(level).provoke(patrol, player);
        }
        return hurt;
    }

    @Override
    public void checkDespawn() {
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
        return battleId == null && super.canUsePortal(allowPassengers);
    }

    @Override
    public boolean removeWhenFarAway(double distanceSquared) {
        return false;
    }
}
