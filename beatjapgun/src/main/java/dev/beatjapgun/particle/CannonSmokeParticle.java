package dev.beatjapgun.particle;

import dev.beatjapgun.BeatjapGun;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.CampfireSmokeParticle;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.data.AtlasIds;
import net.minecraft.resources.Identifier;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterParticleProvidersEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class CannonSmokeParticle extends CampfireSmokeParticle {
    @SubscribeEvent public static void register(RegisterParticleProvidersEvent event) {
        event.registerSpecial(FireParticles.CANNON_SMOKE.get(), (type, level, x, y, z, dx, dy, dz, random) -> {
            var atlas = Minecraft.getInstance().getAtlasManager().getAtlasOrThrow(AtlasIds.PARTICLES);
            var sprite = atlas.getSprite(Identifier.withDefaultNamespace("big_smoke_" + (2 + random.nextInt(5))));
            return new CannonSmokeParticle(level, x, y, z, dx, dy, dz, sprite);
        });
    }

    private CannonSmokeParticle(ClientLevel level, double x, double y, double z, double dx, double dy, double dz,
                                TextureAtlasSprite sprite) {
        super(level, x, y, z, dx, dy, dz, false, sprite);
        hasPhysics = false;
        lifetime = 76 + random.nextInt(12);
        setAlpha(.9F);
        float grey = .65F + random.nextFloat() * .35F;
        setColor(grey, grey, grey);
        yd *= .5 + random.nextDouble();
        // Grow at the lateral drift rate, then let vanilla smoke fade out.
        quadSize = (float) Math.hypot(dx, dz) * FireParticles.EXPANSION_TICKS * (.8F + .2F * random.nextFloat());
    }

    @Override public float getQuadSize(float partialTick) {
        return quadSize * (1 + Math.min(1, (age + partialTick) / FireParticles.EXPANSION_TICKS));
    }
}
