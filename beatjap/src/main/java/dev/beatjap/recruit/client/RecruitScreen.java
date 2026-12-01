package dev.beatjap.recruit.client;

import dev.beatjap.Beatjap;
import dev.beatjap.recruit.RecruitPackets;
import dev.beatjap.recruit.Recruitment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class RecruitScreen extends Screen {
    private final RecruitPackets.ChooseFaction request;

    private RecruitScreen(RecruitPackets.ChooseFaction request) {
        super(Recruitment.text("choose_faction"));
        this.request = request;
    }

    @SubscribeEvent
    public static void register(RegisterClientPayloadHandlersEvent event) {
        event.register(RecruitPackets.ChooseFaction.TYPE,
                (packet, context) -> Minecraft.getInstance().gui.setScreen(new RecruitScreen(packet)));
    }

    @Override
    protected void init() {
        int y = (height - request.factions().size() * 24) / 2;
        int buttonWidth = Math.min(180, width - 20);
        for (var faction : request.factions()) {
            addRenderableWidget(Button.builder(Recruitment.text("faction." + faction.getSerializedName()), button -> {
                ClientPacketDistributor.sendToServer(new RecruitPackets.SelectFaction(request.token(), faction));
                onClose();
            }).bounds((width - buttonWidth) / 2, y, buttonWidth, 20).build());
            y += 24;
        }
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
        super.extractRenderState(graphics, mouseX, mouseY, partialTick);
        graphics.centeredText(font, title, width / 2, (height - request.factions().size() * 24) / 2 - 18, 0xFFFFFFFF);
    }

    @Override public boolean isPauseScreen() { return false; }
}
