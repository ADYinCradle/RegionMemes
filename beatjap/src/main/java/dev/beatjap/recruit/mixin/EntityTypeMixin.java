package dev.beatjap.recruit.mixin;

import dev.beatjap.soldier.FactionSoldier;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnRequest;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(EntityType.class)
abstract class EntityTypeMixin {
    // Entity data can bypass Mob.finalizeSpawn, including structure templates and custom spawners.
    @Inject(method = "create(Lnet/minecraft/world/level/Level;Lnet/minecraft/world/entity/EntitySpawnRequest;)Lnet/minecraft/world/entity/Entity;",
            at = @At("RETURN"))
    private void beatjap$captureSoldierOrigin(Level level, EntitySpawnRequest request, CallbackInfoReturnable<Entity> callback) {
        if (callback.getReturnValue() instanceof FactionSoldier soldier) {
            soldier.recordCreationReason(request.reason());
        }
    }
}
