package dev.beatjapgun.industry.mixin;

import dev.beatjapgun.armor.PlateDamage;
import java.util.Stack;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.common.damagesource.DamageContainer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(LivingEntity.class)
abstract class LivingEntityMixin {
    @Shadow protected Stack<DamageContainer> damageContainers;

    // Both cooldown paths reach this point after blocking and before armor wear.
    @Inject(method = "hurtServer", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;actuallyHurt(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/damagesource/DamageSource;F)V"))
    private void beatjapgun$absorb(ServerLevel level, DamageSource source, float amount, CallbackInfoReturnable<Boolean> result) {
        PlateDamage.absorb(level, (LivingEntity) (Object) this, damageContainers.peek());
    }
}
