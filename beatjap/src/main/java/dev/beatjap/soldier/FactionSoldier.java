package dev.beatjap.soldier;

import dev.beatjap.Beatjap;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.Identifier;
import net.minecraft.world.DifficultyInstance;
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
    private final SoldierFaction faction;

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
    }

    @Override
    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        setUnitOrRandom(input.getStringOr("unit", ""));
    }

    private void setUnitOrRandom(String value) {
        Identifier id = parseUnitId(value);
        if (findUnit(id) == null) {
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
        this.goalSelector.addGoal(7, new WaterAvoidingRandomStrollGoal(this, 1.0));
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
    }

    @Override
    public boolean canAttack(LivingEntity target) {
        return !(target instanceof AbstractVillager)
                && (!(target instanceof FactionSoldier soldier) || faction.isEnemyOf(soldier.faction))
                && super.canAttack(target);
    }

    @Override
    public boolean removeWhenFarAway(double distanceSquared) {
        return false;
    }
}
