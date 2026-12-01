package dev.regionalmemes.humor.client;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.HumorSpeech;
import dev.regionalmemes.humor.Region;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.VillagerRenderer;
import net.minecraft.client.renderer.entity.state.VillagerRenderState;
import net.minecraft.network.chat.Component;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderLivingEvent;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;

@EventBusSubscriber(modid = RegionalMemes.MOD_ID, value = Dist.CLIENT)
public final class HumorLabels {
    private record Text(Component origin, Component speech) {}
    private static final ContextKey<Text> TEXT = new ContextKey<>(Humor.id("villager_text"));

    @SubscribeEvent
    public static void register(RegisterRenderStateModifiersEvent event) {
        event.registerEntityModifier(VillagerRenderer.class, HumorLabels::extract);
    }

    private static void extract(Villager villager, VillagerRenderState state) {
        var config = Humor.LABELS.get();
        var origin = Humor.origin(villager).filter(value ->
                        config == Humor.Labels.ALL || config == Humor.Labels.MIGRANTS && value.migrant())
                .flatMap(value -> Humor.region(villager.level().registryAccess(), value.region()).map(Region::displayName)
                        .map(name -> value.visibleRole().<Component>map(role -> Component.translatable(
                                "meme.regional_memes.origin_role", name, Component.translatable(role))).orElseGet(() ->
                                Component.translatable("meme.regional_memes.origin", name))))
                .map(component -> component.copy().withStyle(ChatFormatting.GRAY))
                .orElse(null);
        var speech = HumorSpeech.current(villager).orElse(null);
        state.setRenderData(TEXT, origin == null && speech == null ? null : new Text(origin, speech));
    }

    @SubscribeEvent
    public static void draw(RenderLivingEvent.Post<?, ?, ?> event) {
        if (!(event.getRenderState() instanceof VillagerRenderState state) || state.isInvisible || state.distanceToCameraSq > 32 * 32) return;
        var data = state.getRenderData(TEXT);
        if (data == null) return;
        var camera = Minecraft.getInstance().gameRenderer.gameRenderState().levelRenderState.cameraRenderState;
        var pose = event.getPoseStack();
        double height = state.nameTagAttachment == null ? state.boundingBoxHeight : state.nameTagAttachment.y;
        if (state.nameTag != null) height += .28;
        if (state.scoreText != null) height += .26;
        if (data.origin != null) {
            pose.pushPose();
            pose.translate(0, height, 0);
            pose.scale(.78F, .78F, .78F);
            event.getSubmitNodeCollector().submitNameTag(pose, Vec3.ZERO, 0, data.origin, false, state.lightCoords, camera);
            pose.popPose();
            height += .24;
        }
        if (data.speech != null) {
            event.getSubmitNodeCollector().submitNameTag(pose, new Vec3(0, height, 0), 0,
                    data.speech, false, state.lightCoords, camera);
        }
    }

    private HumorLabels() {}
}
