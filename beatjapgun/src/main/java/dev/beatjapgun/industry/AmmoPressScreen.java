package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.AmmoPressBlockEntity.Caliber;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class AmmoPressScreen extends AbstractContainerScreen<AmmoPressMenu> {
    private static final int WIDTH = 176, HEIGHT = 203;
    private static final Identifier CHEST = Identifier.withDefaultNamespace("textures/gui/container/generic_54.png");
    private static final String[] SLOT_LABELS = {"cases", "powder", "metal", "output"};
    private final Button[] caliberButtons = new Button[Caliber.VALUES.length];
    private Button press;

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(AmmoPressBlock.MENU.get(), AmmoPressScreen::new);
    }

    public AmmoPressScreen(AmmoPressMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, WIDTH, HEIGHT);
    }

    private static Component label(String key) { return Component.translatable("ammo_press.beatjapgun." + key); }

    @Override protected void init() {
        super.init();
        for (var caliber : Caliber.VALUES) {
            int index = caliber.ordinal();
            caliberButtons[index] = addButton(index, Component.literal(caliber.label), caliber.batch().getHoverName());
        }
        press = addButton(AmmoPressMenu.PRESS, label("press"), label("materials"));
        refreshButtons();
    }

    private Button addButton(int index, Component caption, Component tooltip) {
        return addRenderableWidget(Button.builder(caption, button -> {
            if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, index);
        }).bounds(leftPos + 8 + 54 * (index % 3), topPos + 60 + 23 * (index / 3), 52, 20)
                .tooltip(Tooltip.create(tooltip)).build());
    }

    private void refreshButtons() {
        for (var caliber : Caliber.VALUES) {
            int index = caliber.ordinal();
            var caption = Component.literal(caliber.label);
            if (menu.selection() == index) caption.withStyle(ChatFormatting.YELLOW, ChatFormatting.UNDERLINE);
            caliberButtons[index].setMessage(caption);
        }
        press.active = menu.manualReady();
    }

    @Override protected void containerTick() {
        super.containerTick();
        refreshButtons();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mouseX, int mouseY, float partialTick) {
        super.extractBackground(g, mouseX, mouseY, partialTick);
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, leftPos, topPos, 0, 0, WIDTH, 107, 256, 256);
        g.blit(RenderPipelines.GUI_TEXTURED, CHEST, leftPos, topPos + 107, 0, 126, WIDTH, 96, 256, 256);
        g.fill(leftPos + 7, topPos + 17, leftPos + 169, topPos + 107, 0xffc6c6c6);
        for (int i = 0; i < SLOT_LABELS.length; i++) {
            var slot = menu.getSlot(i);
            g.blit(RenderPipelines.GUI_TEXTURED, CHEST, leftPos + slot.x - 1, topPos + slot.y - 1, 7, 17, 18, 18, 256, 256);
        }
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mouseX, int mouseY) {
        super.extractLabels(g, mouseX, mouseY);
        for (int i = 0; i < SLOT_LABELS.length; i++) {
            var label = label(SLOT_LABELS[i]);
            int x = menu.getSlot(i).x + 8 - font.width(label) / 2;
            g.text(font, label, x, 23, 0xff404040, false);
        }
    }
}
