package dev.tides.client.mixin;

import dev.tides.client.TidesClient;
import net.minecraft.client.Camera;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Camera.class)
abstract class ShoulderCameraMixin {
    @Shadow private float roll;
    @Shadow protected abstract void setRotation(float yaw, float pitch, float roll);
    @Unique private Vec3 tides$focus;

    // Orbit the boom before vanilla clips its full length against the world.
    @Inject(method = "alignWithEntity", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/Camera;getMaxZoom(F)F"))
    private void tides$orbit(float partial, CallbackInfo ci) {
        Camera camera = (Camera) (Object) this;
        var mc = Minecraft.getInstance();
        float t = TidesClient.shoulder(partial);
        if (t <= 0 || mc.options.getCameraType() != CameraType.THIRD_PERSON_BACK
                || camera.isPanoramicMode() || camera.entity() != mc.player) return;
        var facing = Vec3.directionFromRotation(camera.xRot(), camera.yRot());
        tides$focus = camera.position().add(facing.scale(TidesClient.focalDistance(partial)));
        setRotation(camera.yRot() - 34 * t, Mth.clamp(camera.xRot() + 18 * t, -89, 89), roll);
    }

    // Reframe from the actual, collision-limited point. The player's aim is unchanged.
    @Inject(method = "alignWithEntity", at = @At("RETURN"))
    private void tides$frame(float partial, CallbackInfo ci) {
        if (tides$focus == null) return;
        Camera camera = (Camera) (Object) this;
        var delta = tides$focus.subtract(camera.position());
        tides$focus = null;
        float yaw = (float) Math.toDegrees(Math.atan2(-delta.x, delta.z));
        float pitch = (float) -Math.toDegrees(Math.atan2(delta.y, delta.horizontalDistance()));
        setRotation(camera.yRot() + Mth.wrapDegrees(yaw - camera.yRot()), pitch, roll);
    }
}
