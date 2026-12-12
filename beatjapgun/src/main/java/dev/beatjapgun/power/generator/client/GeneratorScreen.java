package dev.beatjapgun.power.generator.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.client.MachineScreen;
import dev.beatjapgun.power.generator.FuelGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.generator.GeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorKind;
import dev.beatjapgun.power.generator.GeneratorMenu;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class GeneratorScreen extends MachineScreen<GeneratorMenu> {
    private static final Identifier FUEL = Armory.id("textures/gui/container/fuel_generator.png");
    private static final Identifier AMBIENT = Armory.id("textures/gui/container/ambient_generator.png");
    private static final Identifier AMBIENT_POWER = Armory.id("container/ambient_generator/energy_fill");
    private static final Identifier FUEL_POWER = sprite("energy_fill"), FLAME = sprite("lit_progress"),
            WATER_TRACK = sprite("water_track"), WATER = sprite("water_fill"), BUCKET = sprite("empty_bucket_slot");

    private static Identifier sprite(String name) { return Armory.id("container/fuel_generator/" + name); }

    private GeneratorScreen(GeneratorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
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

    private Component status() {
        if (menu.damaged()) return machine("damaged");
        if (menu.paused()) return machine("paused");
        if (menu.generated() > 0) return machine("generating");
        if (menu.energy() == GeneratorBlockEntity.CAPACITY) return machine("full");
        if (menu.kind.ambient()) return machine(menu.kind == GeneratorKind.WIND ? "no_wind" : "no_flow");
        if (menu.fuelTicks() > 0) return machine("ready");
        if (!menu.getSlot(FuelGeneratorBlockEntity.FUEL).hasItem()) return machine("no_fuel");
        if (menu.kind == GeneratorKind.STEAM && menu.water() == 0) return machine("no_water");
        if (menu.kind == GeneratorKind.DIESEL) {
            var buckets = menu.getSlot(FuelGeneratorBlockEntity.EMPTY_BUCKET).getItem();
            if (!buckets.isEmpty() && buckets.getCount() == buckets.getMaxStackSize()) return machine("clear_output");
        }
        return machine("ready");
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        labels(g, mx, my, status(), menu.damaged());
        var output = machine("generation", menu.generated());
        if (menu.kind.ambient()) {
            readout(g, Component.translatable("container.beatjapgun.generator.efficiency", menu.efficiency()), 33);
            readout(g, output, 45);
        } else g.text(font, output, 168 - font.width(output), inventoryLabelY, INK, false);
    }

    @Override protected @Nullable Component slotHint(int index) {
        if (menu.kind == GeneratorKind.DIESEL && index == FuelGeneratorBlockEntity.EMPTY_BUCKET)
            return machine("empty_bucket");
        if (index != FuelGeneratorBlockEntity.FUEL) return null;
        return switch (menu.kind) {
            case STEAM -> machine("coal");
            case CHARCOAL -> machine("charcoal");
            case DIESEL -> machine("diesel");
            case WIND, WATER_WHEEL -> null;
        };
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(menu.kind.ambient() ? 43 : 153, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, machine("energy", menu.energy(), GeneratorBlockEntity.CAPACITY), mx, my);
        } else if (menu.kind == GeneratorKind.STEAM && isHovering(135, 22, 13, 42, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(Component.translatable("container.beatjapgun.generator.water",
                    menu.water(), FuelGeneratorBlockEntity.TANK), machine("refill")), mx, my);
        } else if (!menu.kind.ambient() && isHovering(56, 33, 14, 14, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.generator.fuel",
                    Math.ceilDiv(menu.fuelTicks(), 20)), mx, my);
        }
    }
}
