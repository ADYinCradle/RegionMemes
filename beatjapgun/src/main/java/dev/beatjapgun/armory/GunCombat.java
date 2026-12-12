package dev.beatjapgun.armory;

import dev.beatjapgun.armor.PlateDamage;
import dev.beatjapgun.enchant.GunEnchantConfig;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierConfig;
import dev.beatjapgun.industry.MaterialTier;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.damagesource.CombatRules;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.damagesource.DamageContainer;
import net.neoforged.neoforge.entity.PartEntity;
import net.neoforged.neoforge.event.entity.living.ArmorHurtEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import org.jspecify.annotations.Nullable;

public final class GunCombat {
    public static final ResourceKey<DamageType> SHOT = ResourceKey.create(Registries.DAMAGE_TYPE, Armory.id("workshop_shot"));
    private static final TagKey<EntityType<?>> BOSSES = TagKey.create(Registries.ENTITY_TYPE, Armory.id("bosses"));
    private static final TagKey<Item> STEEL_HELMETS = TagKey.create(Registries.ITEM,
            Identifier.fromNamespaceAndPath("beatjap", "steel_helmets"));
    private static final Map<LivingEntity, Long> BOSS_HITS = new WeakHashMap<>();

    public enum HelmetImpact { NONE, STOPPED, RICOCHET }

    public static final class Gunshot extends DamageSource {
        private final ItemStack gun;
        public final double distance;
        final HelmetImpact helmet;
        final boolean fastBossHit, headshot;
        final int piercing;

        Gunshot(Holder<DamageType> type, LivingEntity shooter, ItemStack gun, double distance, HelmetImpact helmet,
                boolean fastBossHit, boolean headshot, int piercing) {
            super(type, shooter, shooter);
            this.gun = gun;
            this.distance = distance;
            this.helmet = helmet;
            this.fastBossHit = fastBossHit;
            this.headshot = headshot;
            this.piercing = piercing;
        }

        @Override public ItemStack getWeaponItem() { return gun; }
    }

    private GunCombat() {}

    public static HitResult trace(Player player, Vec3 eye, Vec3 look, double range) {
        var block = clip(player, eye, look, range);
        var entity = nextTarget(player, eye, block.getLocation(), Set.of());
        return entity == null ? block : entity;
    }

    private static BlockHitResult clip(Player player, Vec3 eye, Vec3 look, double range) {
        return player.level().clipIncludingBorder(new ClipContext(eye, eye.add(look.scale(range)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
    }

    private static Entity owner(Entity target) {
        return target instanceof PartEntity<?> part ? part.getParent() : target;
    }

    private static @Nullable EntityHitResult nextTarget(Player player, Vec3 eye, Vec3 end, Set<Entity> seen) {
        return ProjectileUtil.getEntityHitResult(player.level(), player, eye, end, new AABB(eye, end).inflate(1),
                target -> target.canBeHitByProjectile() && !target.isSpectator()
                        && !player.isPassengerOfSameVehicle(target) && !seen.contains(owner(target)), 0);
    }

    static Armory.ShotRecoil recoil(WeaponBody body, MaterialTier tier) {
        float scale = body == WeaponBody.TYPE_38 ? .7F : 1F;
        if (tier == MaterialTier.NETHERITE || tier == MaterialTier.STAR) scale *= .85F;
        return new Armory.ShotRecoil(body.type.recoilPitch * scale, body.type.recoilYaw * scale);
    }

    static Vec3 spread(Vec3 look, double degrees, MaterialTier tier, RandomSource random) {
        if (tier == MaterialTier.DIAMOND || tier == MaterialTier.NETHERITE || tier == MaterialTier.STAR) degrees *= .9;
        Vec3 side = look.cross(Math.abs(look.y) > .99 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        Vec3 up = side.cross(look);
        double cos = 1 - random.nextDouble() * (1 - Math.cos(Math.toRadians(degrees)));
        double sin = Math.sqrt(1 - cos * cos);
        double azimuth = random.nextDouble() * 2 * Math.PI;
        return look.scale(cos).add(side.scale(sin * Math.cos(azimuth))).add(up.scale(sin * Math.sin(azimuth)));
    }

    public static boolean isHeadshot(AABB box, double hitY) {
        return hitY >= box.minY + box.getYsize() * .75;
    }

    public static float damage(float base, double distance, double range, boolean headshot, boolean boss, HelmetImpact helmet) {
        if (distance > range) return 0;
        float falloff = (float) (1 - Math.max(0, distance / range - .6));
        if (!headshot) return base * falloff;
        float multiplier = helmet == HelmetImpact.STOPPED ? 1.25F : boss ? 1.5F : 2F;
        if (helmet == HelmetImpact.RICOCHET) multiplier *= .3F;
        return base * falloff * multiplier;
    }

    static HitResult fire(ServerLevel level, Player shooter, ItemStack gun, WeaponBody body, GunLoadout load,
                          Vec3 eye, Vec3 direction) {
        double range = load.range(body, gun);
        var block = clip(shooter, eye, direction, range);
        Vec3 end = block.getLocation();
        var first = nextTarget(shooter, eye, end, Set.of());
        if (first == null) return block;

        int piercing = GunEnchantment.ARMOR_PIERCING.level(gun);
        int extra = piercing > 0 ? 0 : Math.min(2, GunEnchantment.OVERPENETRATION.level(gun));
        Set<Entity> seen = extra == 0 ? Set.of() : new HashSet<>();
        var hit = first;
        for (int i = 0; hit != null; i++) {
            var target = hit.getEntity();
            double distance = Math.min(eye.distanceTo(hit.getLocation()), range);
            float torso = load.damage(body, shooter, gun, target, distance);
            if (i > 0) torso *= GunEnchantConfig.secondaryDamage();
            hit(level, shooter, gun, body, hit, distance, range, torso, piercing);
            if (i == extra) break;
            seen.add(owner(target));
            hit = nextTarget(shooter, eye, end, seen);
        }
        return first;
    }

    public static void hit(ServerLevel level, Player shooter, WeaponBody body, Vec3 eye, EntityHitResult hit,
                           double range, float torsoDamage, int piercing) {
        hit(level, shooter, shooter.getWeaponItem(), body, hit, Math.min(eye.distanceTo(hit.getLocation()), range),
                range, torsoDamage, piercing);
    }

    private static void hit(ServerLevel level, Player shooter, ItemStack gun, WeaponBody body, EntityHitResult hit,
                            double distance, double range, float torsoDamage, int piercing) {
        hit(level, shooter, gun, hit, distance, range, torsoDamage, piercing, body.interval, body.type.oneHanded);
    }

    public static void mountedHit(ServerLevel level, LivingEntity shooter, ItemStack kit, EntityHitResult hit,
            double distance, double range, float torsoDamage, int interval) {
        var piercing = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT)
                .getOrThrow(GunEnchantment.ARMOR_PIERCING.key);
        int rank = Math.min(kit.getEnchantmentLevel(piercing), piercing.value().getMaxLevel());
        hit(level, shooter, kit, hit, distance, range, torsoDamage, rank, interval, false);
    }

    private static void hit(ServerLevel level, LivingEntity shooter, ItemStack gun, EntityHitResult hit,
            double distance, double range, float torsoDamage, int piercing, int interval, boolean oneHanded) {
        var target = hit.getEntity();
        if (target instanceof Player other && shooter instanceof Player player && !player.canHarmPlayer(other)) return;
        var living = target instanceof LivingEntity entity ? entity : null;
        boolean boss = living != null && target.typeHolder().is(BOSSES);
        boolean fastBossHit = boss && interval <= 4;
        long now = level.getGameTime();
        if (fastBossHit && now < BOSS_HITS.getOrDefault(living, Long.MIN_VALUE)) return;

        boolean headshot = living != null && isHeadshot(target.getBoundingBox(), hit.getLocation().y);
        var helmet = HelmetImpact.NONE;
        if (headshot && living.getItemBySlot(EquipmentSlot.HEAD).is(STEEL_HELMETS)) {
            if (!oneHanded) helmet = HelmetImpact.STOPPED;
            else if (shooter.getRandom().nextFloat() < .3F) helmet = HelmetImpact.RICOCHET;
        }
        var source = new Gunshot(level.registryAccess().lookupOrThrow(Registries.DAMAGE_TYPE).getOrThrow(SHOT),
                shooter, gun, distance, helmet, fastBossHit, headshot, piercing);
        if (target.hurtServer(level, source, damage(torsoDamage, distance, range, headshot, boss, helmet))) {
            if (fastBossHit) BOSS_HITS.put(living, now + 4);
            if (helmet == HelmetImpact.RICOCHET)
                level.playSound(null, target.blockPosition(), SoundEvents.ANVIL_HIT, SoundSource.PLAYERS, .55F, 1.8F);
        }
    }

    static void armorEffect(LivingIncomingDamageEvent event) {
        if (!event.getSource().is(SHOT)) {
            PlateDamage.other(event);
            return;
        }
        final int piercing;
        boolean headshot = false;
        int cooldown = 0;
        if (event.getSource() instanceof Gunshot shot) {
            piercing = shot.piercing;
            headshot = shot.headshot;
            if (shot.fastBossHit) cooldown = 14;
        } else {
            piercing = 0; // Plain damage sources, e.g. /damage, carry no shot metadata.
        }
        if (!headshot) PlateDamage.shot(event, piercing);
        event.setInvulnerabilityTicks(cooldown);
        event.addReductionModifier(DamageContainer.Reduction.ARMOR, (damage, reduction) -> {
            float amount = damage.getNewDamage();
            if (piercing > 0) {
                var target = event.getEntity();
                float armor = GunTierConfig.effectiveArmor(target.getArmorValue(), piercing);
                reduction = amount - CombatRules.getDamageAfterAbsorb(target, amount, damage.getSource(),
                        armor, (float) target.getAttributeValue(Attributes.ARMOR_TOUGHNESS));
            }
            return GunTierConfig.shotReduction(amount, reduction);
        });
    }

    static void helmetWear(ArmorHurtEvent event) {
        if (event.getDamageSource() instanceof Gunshot shot && shot.helmet != HelmetImpact.NONE
                && event.getArmorItemStack(EquipmentSlot.HEAD).is(STEEL_HELMETS))
            event.setNewDamage(EquipmentSlot.HEAD, 15);
    }
}
