package dev.beatjapgun.power.generator.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.generator.FuelGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.generator.GeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorKind;
import dev.beatjapgun.power.generator.GeneratorMenu;
import net.minecraft.client.gui.GuiGraphicsExtractor;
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
public final class GeneratorScreen extends AbstractContainerScreen<GeneratorMenu> {
    private static final Identifier FUEL = Armory.id("textures/gui/container/fuel_generator.png");
    private static final Identifier AMBIENT = Armory.id("textures/gui/container/ambient_generator.png");
    private static final Identifier AMBIENT_POWER = Armory.id("container/ambient_generator/energy_fill");
    private static final Identifier FUEL_POWER = sprite("energy_fill"), FLAME = sprite("lit_progress"),
            WATER_TRACK = sprite("water_track"), WATER = sprite("water_fill"), BUCKET = sprite("empty_bucket_slot");

    private static Identifier sprite(String name) { return Armory.id("container/fuel_generator/" + name); }

    private GeneratorScreen(GeneratorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, 176, 166);
        titleLabelY = 4;
        inventoryLabelY = 71;
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(GeneratorBlock.FUEL_MENU.get(), GeneratorScreen::new);
        event.register(GeneratorBlock.AMBIENT_MENU.get(), GeneratorScreen::new);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        boolean ambient = menu.kind.ambient();
        g.blit(RenderPipelines.GUI_TEXTURED, ambient ? AMBIENT : FUEL, leftPos, topPos, 0, 0, 176, 166, 256, 256);
        gauge(g, ambient ? AMBIENT_POWER : FUEL_POWER, ambient ? 43 : 153, 23, 8, 40,
                menu.energy(), GeneratorBlockEntity.CAPACITY);
        if (ambient) return;
        gauge(g, FLAME, 56, 33, 14, 14, menu.fuelTicks(), menu.kind.burnTicks);
        if (menu.kind == GeneratorKind.STEAM) {
            g.blitSprite(RenderPipelines.GUI_TEXTURED, WATER_TRACK, leftPos + 135, topPos + 22, 13, 42);
            gauge(g, WATER, 139, 23, 8, 40, menu.water(), FuelGeneratorBlockEntity.TANK);
        } else if (menu.kind == GeneratorKind.DIESEL) {
            g.blitSprite(RenderPipelines.GUI_TEXTURED, BUCKET, leftPos + 89, topPos + 48, 22, 22);
        }
    }

    private void gauge(GuiGraphicsExtractor g, Identifier sprite, int x, int y, int w, int h, int value, int total) {
        if (value == 0) return;
        int filled = Math.ceilDiv(h * value, total);
        g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, w, h, 0, h - filled,
                leftPos + x, topPos + y + h - filled, w, filled);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        super.extractLabels(g, mx, my);
        if (menu.kind.ambient()) {
            var efficiency = Component.translatable("container.beatjapgun.generator.efficiency", menu.efficiency());
            var output = "+" + menu.generated() + " FE/t";
            g.text(font, efficiency, 108 - font.width(efficiency) / 2, 33, 0xff404040, false);
            g.text(font, output, 108 - font.width(output) / 2, 44, 0xff404040, false);
        }
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(menu.kind.ambient() ? 43 : 153, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, Component.literal(menu.energy() + " / " + GeneratorBlockEntity.CAPACITY + " FE"), mx, my);
        } else if (menu.kind == GeneratorKind.STEAM && isHovering(135, 22, 13, 42, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.generator.water",
                    menu.water(), FuelGeneratorBlockEntity.TANK), mx, my);
        } else if (!menu.kind.ambient() && isHovering(56, 33, 14, 14, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.generator.fuel",
                    Math.ceilDiv(menu.fuelTicks(), 20)), mx, my);
        }
    }
}
