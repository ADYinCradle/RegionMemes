package dev.beatjapgun.emplaced.suppression.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import dev.beatjapgun.emplaced.suppression.client.TinnitusSound;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundEngine;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(SoundEngine.class)
abstract class SoundEngineMixin {
    // Apply after vanilla's sliders and music fades, both on play and on channel updates.
    @ModifyExpressionValue(method = {"playWithoutEvent", "calculateVolume(Lnet/minecraft/client/resources/sounds/SoundInstance;)F"},
            at = @At(value = "INVOKE", target = "Lnet/minecraft/client/sounds/SoundEngine;calculateVolume(FLnet/minecraft/sounds/SoundSource;)F"),
            require = 2)
    private float beatjapgun$mix(float gain, SoundInstance sound) {
        return TinnitusSound.mix(gain, sound);
    }
}
