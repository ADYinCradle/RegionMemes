package dev.beatjap.battle.mixin;

import dev.beatjap.battle.BattleConfig;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.PatrolSpawner;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(PatrolSpawner.class)
abstract class PatrolSpawnerMixin {
    @Inject(method = "tick", at = @At("HEAD"), cancellable = true)
    private void beatjap$gatePatrol(ServerLevel level, boolean spawnEnemies, CallbackInfo callback) {
        if (!BattleConfig.allowsVanillaPatrols()) {
            callback.cancel();
        }
    }
}
