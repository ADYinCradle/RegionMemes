package dev.beatjapgun.power.processor.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.industry.client.PanelScreen;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorKind;
import dev.beatjapgun.power.processor.ProcessorMenu;
import java.util.List;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Items;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class ProcessorScreen extends PanelScreen<ProcessorMenu> {
    private static final int NOTE = 0xff585f57;
    private final boolean refinery;
    private final int productX;

    private enum Status {
        DAMAGED(Lamp.STOP, machine("damaged")), PAUSED(Lamp.IDLE, machine("paused")), RUNNING(Lamp.RUN, machine("working")),
        POWER(Lamp.WAIT, machine("no_power")), FULL(Lamp.STOP, panel("blocked")), IDLE(Lamp.IDLE, panel("idle")),
        WATER(Lamp.WAIT, machine("water_bucket")), LACK(Lamp.WAIT, panel("lack")),
        INPUTS(Lamp.WAIT, machine("check_inputs")), CHECK(Lamp.WAIT, panel("check"));

        final Lamp lamp;
        final Component label;

        Status(Lamp lamp, Component label) {
            this.lamp = lamp;
            this.label = label;
        }
    }

    private ProcessorScreen(ProcessorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, menu.kind.id);
        refinery = menu.kind == ProcessorKind.OIL_REFINERY;
        productX = menu.getSlot(menu.kind.output).x + 8;
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(ProcessorBlock.MENU.get(), ProcessorScreen::new);
    }

    private Status status() {
        if (menu.damaged()) return Status.DAMAGED;
        if (menu.paused()) return Status.PAUSED;
        if (menu.active()) return Status.RUNNING;
        if (menu.energy() < menu.kind.fePerTick) return Status.POWER;
        var output = menu.getSlot(menu.kind.output).getItem();
        if (!output.isEmpty() && output.getCount() == output.getMaxStackSize()) return Status.FULL;
        int occupied = 0;
        for (int i = 0; i < (refinery ? ProcessorKind.WATER : menu.kind.output); i++)
            if (menu.getSlot(i).hasItem()) occupied++;
        if (occupied == 0) return Status.IDLE;
        if (refinery && !menu.getSlot(ProcessorKind.WATER).hasItem()) return Status.WATER;
        if (menu.kind == ProcessorKind.ARC_FURNACE && occupied == 1) return Status.LACK;
        // A partial stack alone cannot distinguish blocked output from a bad input mix.
        return output.isEmpty() ? Status.INPUTS : Status.CHECK;
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        gauge(g, sprite("energy_fill"), 152, 48, 10, 46, menu.energy(), menu.kind.capacity);
        if (refinery) gauge(g, sprite("oil_fill"), 130, 48, 10, 46, menu.oil(), ProcessorBlockEntity.BUCKET_MB);
        for (int i = 0; i <= menu.kind.output; i++) {
            var slot = menu.getSlot(i);
            if (slot.hasItem()) continue;
            String hint = i == menu.kind.output ? "output_slot"
                    : refinery && i == ProcessorKind.WATER ? "water_bucket_slot" : "input_slot";
            icon(g, hint, slot.x, slot.y, 16, 16);
        }
    }

    private int percent() { return menu.progress() * 100 / menu.kind.ticks; }
    private Component charge() { return machine("charge", menu.energy() * 100 / menu.kind.capacity); }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        var state = status();
        if (state == Status.CHECK && isHovering(104, 5, 62, 15, mx, my))
            g.setTooltipForNextFrame(font, machine("check_slots"), mx, my);
        header(g, mx, my, state.lamp, state.label);
        boolean running = state == Status.RUNNING;
        if (running && menu.kind == ProcessorKind.ARC_FURNACE)
            g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("arc_lit"), 61, 54, 28, 14);
        if (menu.kind == ProcessorKind.PLATE_PRESS || menu.kind == ProcessorKind.VEHICLE_PART_PRESS)
            g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("ram"), 64, running ? 51 : 45, 22, 12);
        int width = Math.ceilDiv(36 * menu.progress(), menu.kind.ticks);
        if (width > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite(running ? "burn_progress" : "burn_stopped"),
                36, 16, 0, 0, 57, 79, width, 16);
        switch (state) {
            case POWER -> g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_gauge"), 147, 44, 20, 54);
            case FULL -> g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_output"), productX - 14, 47, 28, 28);
            case WATER, LACK -> {
                int empty = state == Status.WATER ? ProcessorKind.WATER : menu.getSlot(0).hasItem() ? 1 : 0;
                var slot = menu.getSlot(empty);
                g.blitSprite(RenderPipelines.GUI_TEXTURED, sprite("alert_slot"), slot.x - 2, slot.y - 2, 20, 20);
            }
        }

        int materialY = menu.kind == ProcessorKind.ARC_FURNACE ? 36 : 32;
        caption(g, mx, my, panel("material"), 29, materialY, 44, state == Status.LACK || state == Status.INPUTS ? ALERT : TEXT);
        caption(g, mx, my, panel("product"), productX, 36, 32, state == Status.FULL ? ALERT : TEXT);
        if (refinery) {
            caption(g, mx, my, Component.translatable(Items.WATER_BUCKET.getDescriptionId()), 39, 80, 22,
                    state == Status.WATER ? ALERT : NOTE);
        } else {
            boolean arc = menu.kind == ProcessorKind.ARC_FURNACE;
            caption(g, mx, my, panel(menu.kind == ProcessorKind.PLATE_PRESS ? "plate_mode" : "any_order"),
                    29, arc ? 83 : 89, 44, NOTE);
        }
        caption(g, mx, my, panel("percent", percent()), productX, 83, 32, TEXT);
        g.text(font, fit(charge(), 49), 47, inventoryLabelY, menu.energy() < menu.kind.fePerTick ? ALERT : TEXT, false);
        var rate = fit(panel("rate", menu.kind.fePerTick), 70);
        g.text(font, rate, 168 - font.width(rate), inventoryLabelY, TEXT, false);
    }

    private void caption(GuiGraphicsExtractor g, int mx, int my, Component label, int cx, int y, int width, int color) {
        var line = fit(label, width);
        g.text(font, line, cx - font.width(line) / 2, y, color, false);
        if (font.width(label) > width && isHovering(cx - width / 2, y, width, font.lineHeight, mx, my))
            g.setTooltipForNextFrame(font, label, mx, my);
    }

    @Override protected @Nullable Component slotHint(int index) {
        if (index == menu.kind.output) return machine("output");
        if (index > menu.kind.output) return null;
        if (refinery && index == ProcessorKind.WATER) return machine("water_bucket");
        return machine(menu.kind.id + ".input");
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(147, 32, 20, 66, mx, my)) {
            g.setTooltipForNextFrame(font, machine("energy", menu.energy(), menu.kind.capacity), mx, my);
        } else if (isHovering(47, 108, 49, 9, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(charge(), machine("energy", menu.energy(), menu.kind.capacity)), mx, my);
        } else if (isHovering(57, 79, 36, 16, mx, my) || isHovering(productX - 16, 83, 32, 9, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(machine("progress", percent()),
                    machine("consumption", menu.kind.fePerTick)), mx, my);
        } else if (isHovering(98, 108, 70, 9, mx, my)) {
            g.setTooltipForNextFrame(font, machine("consumption", menu.kind.fePerTick), mx, my);
        } else if (refinery && isHovering(125, 32, 20, 66, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.processor.oil",
                    menu.oil(), ProcessorBlockEntity.BUCKET_MB), mx, my);
        }
    }
}
