package dev.beatjapgun.power.processor.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.client.MachineScreen;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorKind;
import dev.beatjapgun.power.processor.ProcessorMenu;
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
public final class ProcessorScreen extends MachineScreen<ProcessorMenu> {
    private static final Identifier WATER_SLOT = Armory.id("container/oil_refinery/water_bucket_slot");
    private static final Identifier OIL = Armory.id("container/oil_refinery/oil_fill");
    private final Identifier background, arrow, energy;

    private ProcessorScreen(ProcessorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        var path = "container/" + menu.kind.id;
        background = Armory.id("textures/gui/" + path + ".png");
        arrow = Armory.id(path + "/burn_progress");
        energy = Armory.id(path + "/energy_fill");
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(ProcessorBlock.MENU.get(), ProcessorScreen::new);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        g.blit(RenderPipelines.GUI_TEXTURED, background, leftPos, topPos, 0, 0, 176, 166, 256, 256);
        int width = Math.ceilDiv(24 * menu.progress(), menu.kind.ticks);
        if (width > 0) g.blitSprite(RenderPipelines.GUI_TEXTURED, arrow, 24, 16, 0, 0,
                leftPos + 80, topPos + 35, width, 16);
        gauge(g, energy, 153, 23, 8, 40, menu.energy(), menu.kind.capacity);
        if (menu.kind == ProcessorKind.OIL_REFINERY) {
            gauge(g, OIL, 139, 23, 8, 40, menu.oil(), ProcessorBlockEntity.BUCKET_MB);
            var water = menu.getSlot(ProcessorKind.WATER);
            if (!water.hasItem()) g.blitSprite(RenderPipelines.GUI_TEXTURED, WATER_SLOT, leftPos + water.x, topPos + water.y, 16, 16);
        }
    }

    private Component status() {
        if (menu.damaged()) return machine("damaged");
        if (menu.paused()) return machine("paused");
        if (menu.active()) return machine("working");
        if (menu.energy() < menu.kind.fePerTick) return machine("no_power");
        if (menu.kind == ProcessorKind.OIL_REFINERY && !menu.getSlot(ProcessorKind.WATER).hasItem())
            return machine("water_bucket");
        var output = menu.getSlot(menu.kind.output).getItem();
        if (output.isEmpty()) return machine("check_inputs");
        return machine(output.getCount() == output.getMaxStackSize() ? "clear_output" : "check_slots");
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        labels(g, mx, my, status(), menu.damaged());
        var progress = machine("progress", menu.progress() * 100 / menu.kind.ticks);
        g.text(font, progress, 168 - font.width(progress), inventoryLabelY, INK, false);
    }

    @Override protected @Nullable Component slotHint(int index) {
        if (index == menu.kind.output) return machine("output");
        if (index > menu.kind.output) return null;
        if (menu.kind == ProcessorKind.OIL_REFINERY && index == ProcessorKind.WATER) return machine("water_bucket");
        return machine(menu.kind.id + ".input");
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(153, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, machine("energy", menu.energy(), menu.kind.capacity), mx, my);
        } else if (isHovering(80, 35, 24, 16, mx, my)) {
            g.setComponentTooltipForNextFrame(font, List.of(machine("progress", menu.progress() * 100 / menu.kind.ticks),
                    machine("consumption", menu.kind.fePerTick)), mx, my);
        } else if (menu.kind == ProcessorKind.OIL_REFINERY && isHovering(139, 23, 8, 40, mx, my)) {
            g.setTooltipForNextFrame(font, Component.translatable("container.beatjapgun.processor.oil",
                    menu.oil(), ProcessorBlockEntity.BUCKET_MB), mx, my);
        }
    }
}
