package dev.beatjapgun.enchant.mixin;

import dev.beatjapgun.enchant.FlakLining;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Mixin(LivingEntity.class)
abstract class FlakKnockbackMixin {
    // LivingKnockBackEvent omits the damage source.
    @ModifyArg(method = "dealDefaultKnockback", index = 0, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;knockback(DDDLnet/minecraft/world/damagesource/DamageSource;F)V"))
    private double beatjapgun$flak(double power, double x, double z, DamageSource source, float damage) {
        return power * FlakLining.knockback((LivingEntity) (Object) this, source);
    }
}
