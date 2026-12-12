package dev.beatjapgun.armory.client;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.EnumMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.FormattedCharSequence;

public final class AimOverlay {
    private static final Identifier IRON = texture("hand/iron_sight");
    private static final Identifier RIM = texture("hand/scope_rim"), LINES = texture("hand/scope_lines");
    private static final Identifier TAB_OFF = Armory.id("textures/gui/sprites/hud/scope_tab_off.png");
    private static final Identifier TAB_ON = Armory.id("textures/gui/sprites/hud/scope_tab_on.png");
    private static final Identifier SLIDE = texture("arc/slide_normal"), SLIDE_OVER = texture("arc/slide_over");
    private static final Identifier MARK = texture("arc/mark_normal"), MARK_OVER = texture("arc/mark_over");
    private static final EnumMap<Kind, Identifier> MOUNTED = new EnumMap<>(Kind.class);

    static {
        for (var kind : Kind.values()) MOUNTED.put(kind, texture(switch (kind) {
            case MAXIM_TYPE24, TYPE92_HMG, TYPE94_37MM_AT_GUN, PAK36 -> "direct/" + kind.id();
            case MORTAR_82 -> "arc/mortar";
            case TYPE89_DISCHARGER -> "arc/light";
            case TYPE92_INFANTRY_GUN -> "arc/field";
            case BARREL_PROJECTOR -> "arc/drum";
            case TYPE41_MOUNTAIN_GUN, BOFORS_75MM_MOUNTAIN_GUN -> "arc/mountain";
            case TYPE96_150MM_HOWITZER, SFH18 -> "arc/heavy";
        }));
    }

    private static Identifier texture(String name) {
        return Armory.id("textures/gui/aim/" + name + ".png");
    }

    public static Identifier mountedTexture(Kind kind) { return MOUNTED.get(kind); }

    public static boolean visible(Minecraft client) {
        return client.player != null && client.player.isAlive() && !client.player.isSpectator()
                && client.gui.screen() == null && !client.gui.hud.isHidden()
                && client.options.getCameraType().isFirstPerson() && client.getCameraEntity() == client.player;
    }

    private static void layer(GuiGraphicsExtractor g, Identifier image, int x, int y, int w, int h) {
        g.blit(image, x, y, x + w, y + h, 0, 1, 0, 1);
    }

    private static void pair(GuiGraphicsExtractor g, Identifier image, int x, int y, int w, int h) {
        layer(g, image, x, y, w, h);
        g.blit(image, -x - w, y, -x, y + h, 1, 0, 0, 1);
    }

    static void hand(GuiGraphicsExtractor g, boolean scoped, boolean steady, int distance) {
        g.pose().pushMatrix();
        // The hand artwork has an odd-sized center pixel.
        g.pose().translate((g.guiWidth() - 1) * .5F, (g.guiHeight() - 1) * .5F);
        if (scoped) {
            layer(g, RIM, -80, -80, 161, 161);
            layer(g, LINES, -80, -80, 161, 161);
            layer(g, steady ? TAB_ON : TAB_OFF, 52, -60, 8, 8);
        } else layer(g, IRON, -24, -6, 49, 17);
        int ink = distance > 0 ? 0xFFA0A0A0 : steady ? 0xFF66DD81 : scoped ? 0xFFED5C50 : 0xFFEEEEEE;
        g.fill(0, 0, 1, 1, ink);
        g.pose().popMatrix();
        if (distance > 0) {
            var text = Component.translatable("armory.beatjapgun.target_distance", distance);
            line(g, Minecraft.getInstance().font, text.getVisualOrderText(), g.guiHeight() / 2 + 12, ink);
        }
    }

    public static void mounted(GuiGraphicsExtractor g, Kind kind, EmplacementAim aim) {
        var image = mountedTexture(kind);
        g.pose().pushMatrix();
        g.pose().translate(g.guiWidth() * .5F, g.guiHeight() * .5F);
        if (kind.indirect()) {
            // Keep travel within the shortest rail, using the existing preview distance.
            int dy = aim.valid() ? 12 - (int) Math.round(24 * Math.min(1, aim.distance() / kind.range())) : -12;
            pair(g, image, -96, -48, 48, 80);
            pair(g, aim.valid() ? SLIDE : SLIDE_OVER, -86, dy - 6, 32, 12);
            layer(g, aim.valid() ? MARK : MARK_OVER, -18, -18, 36, 36);
        } else if (kind.machineGun()) layer(g, image, -48, -32, 96, 64);
        else layer(g, image, -80, -80, 160, 160);
        g.pose().popMatrix();
    }

    public static void line(GuiGraphicsExtractor g, Font font, FormattedCharSequence text, int y, int color) {
        int width = font.width(text), x = (g.guiWidth() - width) / 2;
        g.fill(x - 4, y - 1, x + width + 4, y + font.lineHeight + 1, 0xD010171B);
        g.text(font, text, x, y, color);
    }
}
