package dev.regionalmemes.guangdong.client;

import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.guangdong.CookingMenu;
import dev.regionalmemes.guangdong.CookingRecipe.Technique;
import dev.regionalmemes.guangdong.GuangdongCooking;
import java.util.EnumMap;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = RegionalMemes.MOD_ID, value = Dist.CLIENT)
public final class CookingScreen extends AbstractContainerScreen<CookingMenu> {
    private static final Identifier WORKBENCH = Identifier.withDefaultNamespace("textures/gui/container/crafting_table.png");
    private static final Identifier SLOT = Identifier.withDefaultNamespace("container/slot");
    private static final int TEXT_COLOR = 0xFF404040;
    private final EnumMap<Technique, Button> buttons = new EnumMap<>(Technique.class);

    public CookingScreen(CookingMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
    }

    @SubscribeEvent
    public static void register(RegisterMenuScreensEvent event) {
        event.register(GuangdongCooking.MENU.get(), CookingScreen::new);
    }

    @Override
    protected void init() {
        super.init();
        int x = leftPos + 51;
        for (Technique technique : Technique.values()) {
            var label = Component.translatable("gui.regional_memes.cooking." + technique.getSerializedName());
            var button = addRenderableWidget(Button.builder(label, clicked -> {
                if (minecraft.gameMode != null) {
                    minecraft.gameMode.handleInventoryButtonClick(menu.containerId, technique.ordinal());
                }
            }).bounds(x, topPos + 56, 55, 14).build());
            button.active = menu.canCook(technique);
            buttons.put(technique, button);
            x += 59;
        }
    }

    @Override
    protected void containerTick() {
        super.containerTick();
        buttons.forEach((technique, button) -> button.active = menu.canCook(technique));
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float partialTick) {
        super.extractBackground(graphics, mouseX, mouseY, partialTick);
        var pipeline = RenderPipelines.GUI_TEXTURED;
        graphics.blit(pipeline, WORKBENCH, leftPos, topPos, 0, 0, imageWidth, imageHeight, 256, 256);
        // Extend the workbench's blank header row over its 3x3 grid, preserving the border and inventory.
        graphics.blit(pipeline, WORKBENCH, leftPos, topPos + 16, 0, 15, imageWidth, 54, imageWidth, 1, 256, 256);
        for (int index = 0; index < CookingMenu.RESULT_SLOT; index++) {
            var slot = menu.getSlot(index);
            graphics.blitSprite(pipeline, SLOT, leftPos + slot.x - 1, topPos + slot.y - 1, 18, 18);
        }
        var result = menu.getSlot(CookingMenu.RESULT_SLOT);
        graphics.blit(pipeline, WORKBENCH, leftPos + result.x - 5, topPos + result.y - 5, 119, 30, 26, 26, 256, 256);
        graphics.blit(pipeline, WORKBENCH, leftPos + 104, topPos + 35, 90, 35, 22, 15, 256, 256);
    }

    @Override
    protected void extractLabels(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        super.extractLabels(graphics, mouseX, mouseY);
        slotLabel(graphics, "ingredient", 0);
        slotLabel(graphics, "seasoning", 1);
        slotLabel(graphics, "dish", CookingMenu.RESULT_SLOT);
        graphics.text(font, "+", 56, 38, TEXT_COLOR, false);
        graphics.text(font, Component.translatable("gui.regional_memes.cooking.technique"), 9, 59, TEXT_COLOR, false);
    }

    private void slotLabel(GuiGraphicsExtractor graphics, String key, int index) {
        var label = Component.translatable("gui.regional_memes.cooking." + key);
        int x = menu.getSlot(index).x + 8 - font.width(label) / 2;
        graphics.text(font, label, x, 20, TEXT_COLOR, false);
    }
}
