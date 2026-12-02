package dev.beatjapgun.industry;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.AmmoPressBlockEntity.Caliber;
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
    private static final int WIDTH = 176, HEIGHT = 166, CALIBER_WIDTH = 80, BUTTON_HEIGHT = 16;
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/ammo_press.png");
    private static final Identifier NORMAL = sprite("button"), HIGHLIGHTED = sprite("button_highlighted"),
            SELECTED = sprite("button_selected"), DISABLED = sprite("button_disabled");
    private static final Identifier[] GHOSTS = {sprite("case_slot"), sprite("powder_slot"), sprite("lead_slot")};
    private Button press;

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(AmmoPressBlock.MENU.get(), AmmoPressScreen::new);
    }

    public AmmoPressScreen(AmmoPressMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, WIDTH, HEIGHT);
        titleLabelY = 4;
        inventoryLabelY = 71;
    }

    @Override protected void init() {
        super.init();
        for (var caliber : Caliber.VALUES) {
            int index = caliber.ordinal();
            var label = caliber.batch().getHoverName();
            addButton(index, 44, 17 + 18 * index, CALIBER_WIDTH, label, label);
        }
        press = addButton(AmmoPressMenu.PRESS, 133, 53, 38, Component.translatable("container.beatjapgun.ammo_press.press"),
                Component.translatable("ammo_press.beatjapgun.materials"));
        press.active = menu.manualReady();
    }

    private Button addButton(int index, int x, int y, int width, Component caption, Component tooltip) {
        var button = new PressButton(index, leftPos + x, topPos + y, width, caption);
        button.setTooltip(Tooltip.create(tooltip));
        return addRenderableWidget(button);
    }

    @Override protected void containerTick() {
        super.containerTick();
        press.active = menu.manualReady();
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mouseX, int mouseY, float partialTick) {
        super.extractBackground(g, mouseX, mouseY, partialTick);
        g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, WIDTH, HEIGHT, WIDTH, HEIGHT);
        for (int i = 0; i < GHOSTS.length; i++) {
            var slot = menu.getSlot(i);
            if (!slot.hasItem())
                g.blitSprite(RenderPipelines.GUI_TEXTURED, GHOSTS[i], leftPos + slot.x, topPos + slot.y, 16, 16);
        }
    }

    private final class PressButton extends Button {
        private final int index;

        PressButton(int index, int x, int y, int width, Component caption) {
            super(x, y, width, BUTTON_HEIGHT, caption, button -> {
                if (minecraft.gameMode != null) minecraft.gameMode.handleInventoryButtonClick(menu.containerId, index);
            }, DEFAULT_NARRATION);
            this.index = index;
        }

        @Override protected void extractContents(GuiGraphicsExtractor g, int mx, int my, float partial) {
            var texture = !active ? DISABLED : menu.selection() == index ? SELECTED
                    : isHoveredOrFocused() ? HIGHLIGHTED : NORMAL;
            g.blitSprite(RenderPipelines.GUI_TEXTURED, texture, getX(), getY(), getWidth(), getHeight());
            int x = getX() + (getWidth() - font.width(getMessage())) / 2;
            g.text(font, getMessage(), x, getY() + (getHeight() - font.lineHeight) / 2, active ? -1 : 0xffb0b0b0, false);
        }
    }

    private static Identifier sprite(String name) { return Armory.id("container/ammo_press/" + name); }
}
