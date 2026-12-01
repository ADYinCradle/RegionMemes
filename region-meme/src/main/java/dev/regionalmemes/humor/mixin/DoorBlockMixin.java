package dev.regionalmemes.humor.mixin;

import dev.regionalmemes.humor.MemeEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.redstone.Orientation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(DoorBlock.class)
abstract class DoorBlockMixin {
    @Inject(method = "setOpen", at = @At("HEAD"), cancellable = true)
    private void regionalMemes$setOpen(Entity actor, Level level, BlockState state, BlockPos pos, boolean open, CallbackInfo info) {
        if (open && level instanceof ServerLevel server && MemeEvents.doorLocked(server, pos, state)) info.cancel();
    }

    @Inject(method = "neighborChanged", at = @At("HEAD"), cancellable = true)
    private void regionalMemes$redstone(BlockState state, Level level, BlockPos pos, Block block, Orientation orientation,
            boolean moved, CallbackInfo info) {
        if (level instanceof ServerLevel server && MemeEvents.doorLocked(server, pos, state)) info.cancel();
    }
}
