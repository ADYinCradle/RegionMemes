package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.ZhumadianChest;
import net.minecraft.world.level.block.entity.BlockEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(BlockEntity.class)
abstract class BlockEntityMixin {
    @Inject(method = "setChanged()V", at = @At("HEAD"))
    private void regionalMemes$ransomChest(CallbackInfo info) {
        ZhumadianChest.changed((BlockEntity) (Object) this);
    }
}
