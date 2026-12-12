package dev.beatjapgun.emplaced.suppression.mixin;

import dev.beatjapgun.emplaced.suppression.MobResponse;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.Brain;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Brain.class)
abstract class BrainMixin {
    // Memories and sensors have already ticked. Behaviors would replace the escape path.
    @Inject(method = "tick", cancellable = true, at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ai/Brain;startEachNonRunningBehavior(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/entity/LivingEntity;)V"))
    private void beatjapgun$behaviors(ServerLevel level, LivingEntity owner, CallbackInfo ci) {
        if (owner instanceof MobResponse.Host host) {
            var response = host.beatjapgun$response();
            if (response != null && response.pausesActions()) ci.cancel();
        }
    }
}
