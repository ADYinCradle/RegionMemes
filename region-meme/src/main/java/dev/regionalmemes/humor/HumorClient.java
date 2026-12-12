package dev.regionalmemes.humor;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.state.VillagerRenderState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.npc.villager.VillagerData;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.entity.npc.villager.VillagerType;
import net.minecraft.world.entity.player.Input;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.material.FogType;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ExtractLevelRenderStateEvent;
import net.neoforged.neoforge.client.event.MovementInputUpdateEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

@EventBusSubscriber(modid = RegionalMemes.MOD_ID, value = Dist.CLIENT)
public final class HumorClient {
    private static final int VILLAGER_COUNT = 6;
    private static final double ORBIT_RADIUS = 2.0;
    private static final float VILLAGER_SCALE = 0.4F;

    @SubscribeEvent
    public static void villageFog(ViewportEvent.RenderFog event) {
        var player = Minecraft.getInstance().player;
        if (player == null || event.getType() != FogType.ATMOSPHERIC || !VillageFog.active(player, event.getCamera().blockPosition())) return;
        var fog = event.getFogData();
        fog.environmentalStart = Math.min(fog.environmentalStart, 6);
        fog.environmentalEnd = Math.min(fog.environmentalEnd, 30);
        fog.skyEnd = Math.min(fog.skyEnd, 42);
        fog.cloudEnd = Math.min(fog.cloudEnd, 42);
    }

    @SubscribeEvent
    public static void invertMovement(MovementInputUpdateEvent event) {
        if (!event.getEntity().hasEffect(HumorItems.HALLUCINATIONS.getDelegate())) {
            return;
        }
        var input = event.getInput();
        var keys = input.keyPresses;
        input.keyPresses = new Input(keys.backward(), keys.forward(), keys.right(), keys.left(),
                keys.jump(), keys.shift(), keys.sprint());
        input.moveVector = input.getMoveVector().scale(-1.0F);
    }

    @SubscribeEvent
    public static void extractDancingVillagers(ExtractLevelRenderStateEvent event) {
        var player = Minecraft.getInstance().player;
        if (player == null || event.getCamera().entity() != player
                || !player.hasEffect(HumorItems.HALLUCINATIONS.getDelegate())) {
            return;
        }

        float partialTick = event.getDeltaTracker().getGameTimeDeltaPartialTick(false);
        double time = player.tickCount + (double) partialTick;
        var center = player.getPosition(partialTick);
        var level = event.getLevel();
        var villagerData = new VillagerData(BuiltInRegistries.VILLAGER_TYPE.getOrThrow(VillagerType.PLAINS),
                BuiltInRegistries.VILLAGER_PROFESSION.getOrThrow(VillagerProfession.NONE), 1);

        for (int i = 0; i < VILLAGER_COUNT; i++) {
            double offset = i * (2 * Math.PI / VILLAGER_COUNT);
            double angle = time * 0.065 + offset;
            double step = time * 0.24 + offset;
            var state = new VillagerRenderState();
            state.entityType = EntityTypes.VILLAGER;
            state.villagerData = villagerData;
            state.pose = Pose.STANDING;
            state.scale = VILLAGER_SCALE;
            state.ageScale = 1.0F;
            state.x = center.x + Math.cos(angle) * ORBIT_RADIUS;
            state.y = center.y + 0.18 + Math.abs(Math.sin(step)) * 0.28;
            state.z = center.z + Math.sin(angle) * ORBIT_RADIUS;
            state.bodyRot = (float) Mth.wrapDegrees(Math.toDegrees(angle)) + 22.0F * Mth.sin(step);
            state.yRot = 35.0F + 15.0F * Mth.sin(step);
            state.xRot = 12.0F * Mth.cos(step);
            state.walkAnimationPos = (float) (time * 0.85 + offset);
            state.walkAnimationSpeed = 0.9F;
            var lightPos = BlockPos.containing(state.x, state.y + 0.5, state.z);
            state.lightCoords = LightCoordsUtil.pack(level.getBrightness(LightLayer.BLOCK, lightPos),
                    level.getBrightness(LightLayer.SKY, lightPos));
            event.getRenderState().entityRenderStates.add(state);
        }
    }
}
