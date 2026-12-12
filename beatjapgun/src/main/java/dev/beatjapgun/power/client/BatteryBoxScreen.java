package dev.beatjapgun.power.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.client.MachineScreen;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.BatteryBoxMenu;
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

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class BatteryBoxScreen extends MachineScreen<BatteryBoxMenu> {
    private static final Identifier BACKGROUND = Armory.id("textures/gui/container/battery_box.png");
    private static final Identifier POWER = Armory.id("container/battery_box/energy_fill");
    private static final int CAPACITY = BatteryBoxBlockEntity.CAPACITY;

    private BatteryBoxScreen(BatteryBoxMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
    }

    @SubscribeEvent public static void register(RegisterMenuScreensEvent event) {
        event.register(BatteryBoxBlock.MENU.get(), BatteryBoxScreen::new);
    }

    @Override public void extractBackground(GuiGraphicsExtractor g, int mx, int my, float partial) {
        super.extractBackground(g, mx, my, partial);
        g.blit(RenderPipelines.GUI_TEXTURED, BACKGROUND, leftPos, topPos, 0, 0, 176, 166, 256, 256);
        gauge(g, POWER, 37, 21, 18, 44, menu.energy(), CAPACITY);
    }

    @Override protected void extractLabels(GuiGraphicsExtractor g, int mx, int my) {
        labels(g, mx, my, machine(menu.damaged() ? "damaged" : "normal"), menu.damaged());
        readout(g, machine("charge", menu.energy() * 100 / CAPACITY), 33);
        readout(g, machine("amount", menu.energy(), CAPACITY), 45);
        var lock = machine(menu.redstoneLocked() ? "locked" : "unlocked");
        g.text(font, lock, 168 - font.width(lock), inventoryLabelY, menu.redstoneLocked() ? WARNING : INK, false);
    }

    @Override protected void extractTooltip(GuiGraphicsExtractor g, int mx, int my) {
        super.extractTooltip(g, mx, my);
        if (isHovering(33, 20, 23, 46, mx, my) || isHovering(65, 25, 87, 36, mx, my)) {
            var state = machine(menu.damaged() ? "no_transfer" : menu.redstoneLocked() ? "charge_only" : "transfer");
            g.setComponentTooltipForNextFrame(font, List.of(machine("energy", menu.energy(), CAPACITY), state), mx, my);
        }
    }
}
