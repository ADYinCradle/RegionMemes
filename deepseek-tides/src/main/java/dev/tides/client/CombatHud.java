package dev.tides.client;

import dev.tides.Action;
import dev.tides.Combat;
import dev.tides.Tides;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class CombatHud {
    private static final int INK = 0xe209151f, GOLD = 0xffffce63, FOAM = 0xffc4ffff;

    @SubscribeEvent
    public static void layers(RegisterGuiLayersEvent event) {
        event.registerBelow(VanillaGuiLayers.SELECTED_ITEM_NAME,
                Identifier.fromNamespaceAndPath(Tides.MOD_ID, "duel"), CombatHud::draw);
    }

    private static void draw(GuiGraphicsExtractor g, DeltaTracker delta) {
        var mc = Minecraft.getInstance();
        var player = mc.player;
        var hud = mc.gui.hud;
        if (hud.isHidden() || player == null || player.isSpectator() || !player.isAlive()) return;
        var state = Combat.state(player);
        float partial = delta.getGameTimeDeltaPartialTick(false);
        if (TidesClient.canSeeTarget()) marker(mc, g, partial);
        if (state.counter(player)) {
            var text = Component.translatable("hud.deepseek_tides.counter", TidesClient.HEAVY.getTranslatedKeyMessage());
            g.text(mc.font, text, g.guiWidth() / 2 + 91 - mc.font.width(text), g.guiHeight() - hud.rightHeight, GOLD);
            hud.rightHeight += 11;
        }
        if (state.action() == Action.CHARGE && Combat.isSword(player) && state.age(player) < Action.CHARGE.duration) {
            int x = g.guiWidth() / 2 - 91;
            int y = g.guiHeight() - hud.leftHeight;
            float ratio = Mth.clamp((state.age(player) + partial) / Combat.CHARGE_TICKS, 0, 1);
            g.fill(x, y, x + 81, y + 5, INK);
            g.fill(x + 1, y + 1, x + 1 + Math.round(79 * ratio), y + 4, ratio < 1 ? GOLD : FOAM);
            hud.leftHeight += 7;
        }
    }

    private static void marker(Minecraft mc, GuiGraphicsExtractor g, float partial) {
        var point = TidesClient.focus(TidesClient.target(), partial);
        var camera = mc.gameRenderer.mainCamera();
        if (Vec3.directionFromRotation(camera.xRot(), camera.yRot()).dot(point.subtract(camera.position())) <= 0) return;
        var projected = mc.gameRenderer.projectPointToScreen(point);
        if (!(Math.abs(projected.x) <= 1 && Math.abs(projected.y) <= 1)) return;
        int x = (int) Math.round((projected.x + 1) * .5 * g.guiWidth());
        int y = (int) Math.round((1 - projected.y) * .5 * g.guiHeight());
        // Open centre leaves the vanilla crosshair and enemy telegraphs unobstructed.
        for (int sign = -1; sign <= 1; sign += 2) {
            for (int i = -3; i <= 3; i++) {
                int u = x + i, v = y + sign * (11 - Math.abs(i));
                g.fill(u - 1, v - 1, u + 2, v + 2, INK);
            }
            for (int i = -3; i <= 3; i++) {
                int u = x + i, v = y + sign * (11 - Math.abs(i));
                g.fill(u, v, u + 1, v + 1, FOAM);
            }
            int tip = x + sign * 10;
            g.fill(tip - 2, y - 2, tip + 3, y + 3, INK);
            g.fill(tip - 1, y - 1, tip + 2, y + 2, FOAM);
        }
    }
}
