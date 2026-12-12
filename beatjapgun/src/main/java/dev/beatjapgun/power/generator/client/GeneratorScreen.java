package dev.beatjapgun.power.generator.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.client.PanelScreen;
import dev.beatjapgun.power.generator.FuelGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.generator.GeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorKind;
import dev.beatjapgun.power.generator.GeneratorMenu;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class GeneratorScreen extends PanelScreen<GeneratorMenu> {
    private static final int CAPACITY = GeneratorBlockEntity.CAPACITY;

    private enum Status {
        DAMAGED(Lamp.STOP, machine("damaged")), PAUSED(Lamp.IDLE, machine("paused")), RUNNING(Lamp.RUN, machine("generating")),
        FULL(Lamp.IDLE, machine("full")), READY(Lamp.IDLE, machine("ready")), NO_WIND(Lamp.WAIT, machine("no_wind")),
        NO_FLOW(Lamp.WAIT, machine("no_flow")), FUEL(Lamp.WAIT, machine("no_fuel")), WATER(Lamp.WAIT, machine("no_water")),
        BLOCKED(Lamp.STOP, panel("blocked"));

        final Lamp lamp;
        final Component label;

        Status(Lamp lamp, Component label) {
            this.lamp = lamp;
            this.label = label;
        }
    }

    private GeneratorScreen(GeneratorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, menu.kind.ambient() ? "ambient_generator" : "fuel_generator");
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(GeneratorBlock.FUEL_MENU.get(), GeneratorScreen::new);
        event.register(GeneratorBlock.AMBIENT_MENU.get(), GeneratorScreen::new);
    }

    private Status status() {
        if (menu.damaged()) return Status.DAMAGED;
        if (menu.paused()) return Status.PAUSED;
        if (menu.generated() > 0) return Status.RUNNING;
        if (menu.energy() == CAPACITY) return Status.FULL;
        if (menu.kind.ambient()) return menu.kind == GeneratorKind.WIND ? Status.NO_WIND : Status.NO_FLOW;
        if (menu.fuelTicks() > 0) return Status.READY;
        if (!menu.getSlot(FuelGeneratorBlockEntity.FUEL).hasItem()) return Status.FUEL;
        if (menu.kind == GeneratorKind.STEAM && menu.water() == 0) return Status.WATER;
        if (menu.kind == GeneratorKind.DIESEL) {
            var buckets = menu.getSlot(FuelGeneratorBlockEntity.EMPTY_BUCKET).getItem();
            if (!buckets.isEmpty() && buckets.getCount() == buckets.getMaxStackSize()) return Status.BLOCKED;
        }
        return Status.READY;
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        gauge(g, sprite("energy_fill"), 152, 48, 10, 46, menu.energy(), CAPACITY);
        if (menu.kind.ambient()) {
            needle(g, 17, menu.efficiency(), 100);
            needle(g, 87, menu.generated(), menu.kind.output);
            return;
        }
        needle(g, 55, menu.generated(), menu.kind.output);
        gauge(g, sprite("lit_progress"), 18, 49, 14, 14, menu.fuelTicks(), menu.kind.burnTicks);
        if (!menu.getSlot(FuelGeneratorBlockEntity.FUEL).hasItem())
            icon(g, menu.kind == GeneratorKind.DIESEL ? "bucket_slot" : "coal_slot", 17, 73, 16, 16);
        switch (menu.kind) {
            case STEAM -> {
                icon(g, "water_track", 117, 32, 20, 66);
                gauge(g, sprite("water_fill"), 122, 48, 10, 46, menu.water(), FuelGeneratorBlockEntity.TANK);
            }
            case CHARCOAL -> icon(g, "coil", 117, 40, 20, 30);
            case DIESEL -> {
                icon(g, "empty_bucket_slot", 113, 39, 28, 56);
                if (!menu.getSlot(FuelGeneratorBlockEntity.EMPTY_BUCKET).hasItem()) icon(g, "bucket_slot", 119, 73, 16, 16);
            }
        }
    }

    private Component efficiency() {
        return Component.translatable("container.beatjapgun.generator.efficiency", menu.efficiency());
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        var state = status();
        header(g, mx, my, state.lamp, state.label);
        switch (state) {
            case FUEL -> g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), 15, 71, 20, 20);
            case WATER -> g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_gauge"), 117, 44, 20, 54);
            case BLOCKED -> g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_output"), 113, 67, 28, 28);
        }
        var output = machine("generation", menu.generated());
        g.text(font, machine("charge", menu.energy() * 100 / CAPACITY), 47, inventoryLabelY, TEXT, false);
        if (menu.kind.ambient()) {
            centered(g, efficiency(), 40, 85, TEXT);
            centered(g, output, 110, 85, TEXT);
        } else {
            centered(g, panel("fuel"), 25, 32, state == Status.FUEL ? ALERT : TEXT);
            centered(g, output, 78, 85, TEXT);
            if (menu.kind == GeneratorKind.DIESEL)
                centered(g, panel("return"), 127, 32, state == Status.BLOCKED ? ALERT : TEXT);
            var remaining = panel("residue", Math.ceilDiv(menu.fuelTicks(), 20));
            g.text(font, remaining, 168 - font.width(remaining), inventoryLabelY, TEXT, false);
        }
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
        if (isHovering(147, 32, 20, 66, mx, my)) {
            g.setTooltipForNextFrame(font, machine("energy", menu.energy(), CAPACITY), mx, my);
        } else if (isHovering(menu.kind.ambient() ? 77 : 45, 32, 66, 46, mx, my)) {
            g.setTooltipForNextFrame(font, machine("generation", menu.generated()), mx, my);
        } else if (menu.kind.ambient() && isHovering(7, 32, 66, 46, mx, my)) {
            g.setTooltipForNextFrame(font, efficiency(), mx, my);
        } else if (menu.kind == GeneratorKind.STEAM && isHovering(117, 32, 20, 66, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(Component.translatable("container.beatjapgun.generator.water",
                    menu.water(), FuelGeneratorBlockEntity.TANK), machine("refill")), mx, my);
        } else if (!menu.kind.ambient() && (isHovering(14, 46, 22, 20, mx, my) || isHovering(98, 108, 70, 9, mx, my))) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.generator.fuel",
                    Math.ceilDiv(menu.fuelTicks(), 20)), mx, my);
        }
    }
}
