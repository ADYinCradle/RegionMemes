package dev.beatjapgun.enchant;

import dev.beatjapgun.armory.GunCombat;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.level.ExplosionKnockbackEvent;

public final class FlakLining {
    private static final Map<DamageSource, Vec3> CENTERS = new WeakHashMap<>();

    private FlakLining() {}

    public static void register() {
        NeoForge.EVENT_BUS.addListener(FlakLining::detonate);
        NeoForge.EVENT_BUS.addListener(FlakLining::reduce);
        NeoForge.EVENT_BUS.addListener(FlakLining::blastKnockback);
    }

    private static void detonate(ExplosionEvent.Detonate event) {
        // A source without a direct entity need not carry the explosion center.
        var explosion = event.getExplosion();
        CENTERS.put(explosion.getDamageSource(), explosion.center());
    }

    private static int level(LivingEntity target, DamageSource source) {
        if (!source.is(GunCombat.SHOT) && !source.is(DamageTypeTags.IS_EXPLOSION)) return 0;
        int level = GunEnchantment.FLAK_LINING.level(target.getItemBySlot(EquipmentSlot.CHEST));
        if (level == 0) return 0;
        double distance;
        if (source instanceof GunCombat.Gunshot shot) distance = shot.distance;
        else {
            Vec3 origin = CENTERS.getOrDefault(source, source.getSourcePosition());
            if (origin == null) return 0;
            distance = origin.distanceTo(target.position());
        }
        return distance > GunEnchantConfig.flakDistance() ? level : 0;
    }

    private static void reduce(LivingDamageEvent.Pre event) {
        int level = level(event.getEntity(), event.getSource());
        if (level > 0) event.setNewDamage((float) (event.getNewDamage() * GunEnchantConfig.flakMultiplier(level)));
    }

    public static double knockback(LivingEntity target, DamageSource source) {
        return level(target, source) > 0 ? GunEnchantConfig.flakKnockback() : 1;
    }

    private static void blastKnockback(ExplosionKnockbackEvent event) {
        if (event.getAffectedEntity() instanceof LivingEntity target) {
            double scale = knockback(target, event.getExplosion().getDamageSource());
            if (scale != 1) event.setKnockbackVelocity(event.getKnockbackVelocity().scale(scale));
        }
    }
}
