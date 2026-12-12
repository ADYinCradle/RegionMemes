package dev.beatjap.skill.mixin;

import dev.beatjap.skill.SkillAttributes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LivingEntity.class)
abstract class LivingEntityMixin {
    // Reconcile after vanilla modifiers change, before vanilla clamps health on removal.
    @Inject(method = "onEffectAdded", at = @At("TAIL"))
    private void beatjap$addEffect(CallbackInfo callback) {
        if ((Object) this instanceof ServerPlayer player) SkillAttributes.effectChanged(player);
    }

    @Inject(method = {"onEffectUpdated", "onEffectsRemoved"}, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/LivingEntity;refreshDirtyAttributes()V"))
    private void beatjap$refreshSkills(CallbackInfo callback) {
        if ((Object) this instanceof ServerPlayer player) SkillAttributes.effectChanged(player);
    }
}
