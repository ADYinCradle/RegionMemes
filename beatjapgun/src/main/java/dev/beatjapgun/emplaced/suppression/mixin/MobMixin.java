package dev.beatjapgun.emplaced.suppression.mixin;

import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import dev.beatjapgun.emplaced.suppression.MobResponse;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.entity.ai.goal.GoalSelector;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import org.jspecify.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Mob.class)
abstract class MobMixin implements MobResponse.Host {
    @Unique private @Nullable MobResponse beatjapgun$response;

    @Override public @Nullable MobResponse beatjapgun$response() { return beatjapgun$response; }
    @Override public void beatjapgun$setResponse(@Nullable MobResponse response) { beatjapgun$response = response; }

    @Inject(method = "serverAiStep", at = @At("HEAD"))
    private void beatjapgun$step(CallbackInfo ci) {
        if (beatjapgun$response != null) beatjapgun$response.step((Mob) (Object) this);
    }

    // Both alternating branches tick targetSelector first. Only pause goalSelector.
    @WrapWithCondition(method = "serverAiStep", at = @At(value = "INVOKE", ordinal = 1,
            target = "Lnet/minecraft/world/entity/ai/goal/GoalSelector;tick()V"))
    private boolean beatjapgun$goals(GoalSelector selector) {
        return beatjapgun$response == null || !beatjapgun$response.pausesActions();
    }

    @WrapWithCondition(method = "serverAiStep", at = @At(value = "INVOKE", ordinal = 1,
            target = "Lnet/minecraft/world/entity/ai/goal/GoalSelector;tickRunningGoals(Z)V"))
    private boolean beatjapgun$runningGoals(GoalSelector selector, boolean all) {
        return beatjapgun$goals(selector);
    }

    @WrapWithCondition(method = "serverAiStep", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ai/navigation/PathNavigation;tick()V"))
    private boolean beatjapgun$navigate(PathNavigation navigation) {
        return beatjapgun$response == null || !beatjapgun$response.stopsMovement();
    }

    @WrapWithCondition(method = "serverAiStep", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/ai/control/MoveControl;tick()V"))
    private boolean beatjapgun$move(MoveControl<?> move) {
        if (beatjapgun$response == null || !beatjapgun$response.stopsMovement()) return true;
        var mob = (Mob) (Object) this;
        mob.setXxa(0);
        mob.setYya(0);
        mob.setSpeed(0);
        return false;
    }
}
