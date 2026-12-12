package dev.beatjapgun.power.io.client;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.io.TransferStatus;
import dev.beatjapgun.power.io.client.view.MachineIoView;
import dev.beatjapgun.power.io.client.view.MachineIoView.Flow;
import dev.beatjapgun.power.io.client.view.MachineIoView.Neighbor;
import dev.beatjapgun.power.io.menu.MachineIOMenu;
import dev.beatjapgun.power.io.menu.MachineIOMenu.FaceSettings;
import java.util.EnumMap;
import java.util.Locale;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.ComponentRenderUtils;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.util.Util;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import org.jspecify.annotations.Nullable;

import static com.mojang.blaze3d.platform.InputConstants.MOUSE_BUTTON_LEFT;
import static com.mojang.blaze3d.platform.InputConstants.MOUSE_BUTTON_RIGHT;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class MachineIoWindow {
    private enum Action {
        RESET(83, 40), NEIGHBORS(123, 22), COPY(145, 13), PASTE(158, 13);

        final int x, width;
        final String key = name().toLowerCase(Locale.ROOT);
        Action(int x, int width) { this.x = x; this.width = width; }
        boolean contains(double mx, double my) { return mx >= x && mx < x + width && my >= 84 && my < 100; }
    }

    private static final int LIGHT = 0xfffff5d5, INK = 0xff383e38;
    private static @Nullable Integer clipboard;
    private final Minecraft client = Minecraft.getInstance();
    private final MachineIOMenu menu;
    private final Direction front;
    private final MachineIoView view;
    private final EnumMap<Direction, Neighbor> neighbors = new EnumMap<>(Direction.class);
    private Direction selected;
    private boolean showNeighbors = true;
    private long hoverSince;
    private @Nullable Direction hovered;
    private @Nullable Direction pressed;
    private boolean rotating, dragging, reverse, reset;
    private double startX, startY;

    public MachineIoWindow(MachineIOMenu menu, BlockState machine) {
        this.menu = menu;
        selected = front = machine.getValue(PoweredMachineBlock.FACING);
        view = new MachineIoView(front);
    }

    @SubscribeEvent public static void logout(ClientPlayerNetworkEvent.LoggingOut event) { clipboard = null; }

    private static MutableComponent label(String key, Object... args) {
        return Component.translatable("gui.beatjapgun.industrial_io." + key, args);
    }

    private static void sprite(GuiGraphicsExtractor g, String name, int x, int y, int w, int h) {
        g.blitSprite(RenderPipelines.GUI_TEXTURED, Armory.id("container/industrial_io/" + name), x, y, w, h);
    }

    public static boolean onTab(double x, double y) {
        return x >= 176 && x < 194 && y >= 30 && y < 52;
    }

    public static void tab(GuiGraphicsExtractor g, int left, int top, int mx, int my, boolean open) {
        int x = left + 176, y = top + 30;
        boolean hot = onTab(mx - left, my - top);
        sprite(g, (open ? "tab_open" : "tab") + (hot ? "_highlighted" : ""), x, y, 18, 22);
        if (hot) g.setTooltipForNextFrame(label("title"), mx, my);
    }

    private static boolean inView(double x, double y) { return x >= 6 && x < 80 && y >= 28 && y < 102; }

    public void press(double x, double y, MouseButtonEvent event) {
        if (event.button() != MOUSE_BUTTON_LEFT && event.button() != MOUSE_BUTTON_RIGHT) return;
        if (inView(x, y)) {
            startX = x;
            startY = y;
            reverse = event.button() == MOUSE_BUTTON_RIGHT;
            rotating = !reverse;
            var sneak = client.options.keyShift.getKey();
            reset = event.hasShiftDown() || sneak.getType() == InputConstants.Type.KEYBOARD
                    && InputConstants.isKeyDown(sneak.getValue());
            pressed = view.pick(x - 6, y - 28);
        } else if (event.button() == MOUSE_BUTTON_LEFT) {
            for (var action : Action.values()) {
                if (!action.contains(x, y)) continue;
                switch (action) {
                    case RESET -> send(MachineIOMenu.RESET_ALL);
                    case NEIGHBORS -> view.setShowNeighbors(showNeighbors = !showNeighbors);
                    case COPY -> clipboard = menu.faceSettings().pasteButton();
                    case PASTE -> { if (clipboard != null) send(clipboard); }
                }
                return;
            }
        }
    }

    public void drag(double x, double y, double dx, double dy) {
        if (!rotating) return;
        if (!dragging) {
            dx = x - startX;
            dy = y - startY;
            if (Math.hypot(dx, dy) < 2) return;
            dragging = true;
            pressed = null;
        }
        view.drag(dx, dy);
    }

    public void release(double x, double y) {
        if (pressed != null && pressed == view.pick(x - 6, y - 28) && Math.hypot(x - startX, y - startY) < 2) {
            selected = pressed;
            send(reset ? MachineIOMenu.resetButton(pressed) : MachineIOMenu.cycleButton(pressed, reverse));
        }
        pressed = null;
        rotating = dragging = false;
    }

    private void send(int button) { client.gameMode.handleInventoryButtonClick(menu.containerId, button); }

    private static Flow flow(TransferStatus status) {
        return switch (status) {
            case IN -> Flow.IN;
            case OUT -> Flow.OUT;
            case BOTH -> Flow.BOTH;
            case IDLE, WAITING, DISCONNECTED, UNLOADED, ROPEWAY_PICKUP, ROPEWAY_DELIVERY -> Flow.NONE;
            default -> Flow.BLOCKED;
        };
    }

    private String faceName() {
        if (selected == Direction.UP || selected == Direction.DOWN) return selected.getSerializedName();
        if (selected == front) return "front";
        if (selected == front.getOpposite()) return "back";
        return selected == front.getCounterClockWise() ? "right" : "left";
    }

    public void extract(GuiGraphicsExtractor g, int left, int top, int mx, int my, FaceSettings settings) {
        int x = mx - left, y = my - top;
        sprite(g, "window", left + 4, top + 26, 168, 78);
        neighbors.clear();
        var level = client.level;
        for (var side : Direction.values()) {
            var pos = settings.pos().relative(side);
            if (!level.hasChunkAt(pos)) continue;
            var state = level.getBlockState(pos);
            if (!state.isAir()) neighbors.put(side, new Neighbor(state, flow(menu.transferStatus(side))));
        }
        var hit = view.pick(x - 6, y - 28);
        if (hit == null && showNeighbors && inView(x, y)) hit = view.neighborAt(x - 6, y - 28, neighbors);
        if (hovered != hit || dragging) {
            hoverSince = Util.getMillis();
            hovered = hit;
        }
        if (hit != null) selected = hit;
        view.extract(g, left + 6, top + 28, level.getBlockState(settings.pos()), settings::mode, neighbors, selected);

        var mode = settings.mode(selected);
        var heading = label("face_mode", label(faceName()), Component.translatable(mode.translationKey()));
        String reason = menu.transferStatus(selected).name().toLowerCase(Locale.ROOT);
        text(g, heading, left + 127, top + 33, 68, LIGHT);
        text(g, label("status." + reason), left + 127, top + 46, 82, INK);
        if (x >= 85 && x < 169 && y >= 30 && y < 56 || hit != null && Util.getMillis() - hoverSince >= 500) {
            var tip = heading.copy().append(" · ").append(label("world." + selected.getSerializedName()));
            var neighbor = neighbors.get(selected);
            if (neighbor != null) tip.append("\n").append(label("adjacent", neighbor.state().getBlock().getName()));
            tip.append("\n").append(label("hint." + reason)).append("\n").append(label("controls").withStyle(ChatFormatting.GRAY));
            tooltip(g, tip, mx, my);
        }
        int px = settings.hasFuel() ? 85 : 94;
        for (var option : FaceMode.values()) {
            if (option == FaceMode.FUEL && !settings.hasFuel()) continue;
            sprite(g, "mode_" + option.getSerializedName(), left + px, top + 61, 16, 16);
            if (mode == option) sprite(g, "mode_selected", left + px, top + 59, 16, 20);
            if (x >= px && x < px + 16 && y >= 59 && y < 79) {
                sprite(g, "mode_highlighted", left + px, top + 59, 16, 20);
                tooltip(g, Component.translatable(option.translationKey()), mx, my);
            }
            px += 17;
        }
        for (var action : Action.values()) {
            boolean hot = action.contains(x, y), disabled = action == Action.PASTE && clipboard == null;
            boolean on = action == Action.NEIGHBORS && showNeighbors;
            String suffix = disabled ? "_disabled" : (on ? "_selected" : "") + (hot ? "_highlighted" : "");
            sprite(g, "button" + suffix, left + action.x, top + 84, action.width, 16);
            text(g, label(action.key), left + action.x + action.width / 2, top + 88, action.width - 4,
                    disabled ? 0xffc6cbc2 : hot || on ? 0xff342516 : LIGHT);
            if (hot) tooltip(g, label(action.key + (action == Action.NEIGHBORS ? on ? "_on" : "_off"
                    : disabled ? "_empty" : "_hint")), mx, my);
        }
    }

    private void text(GuiGraphicsExtractor g, Component text, int cx, int y, int width, int color) {
        var font = client.font;
        var line = font.width(text) > width ? ComponentRenderUtils.clipText(text, font, width) : text.getVisualOrderText();
        g.text(font, line, cx - font.width(line) / 2, y, color, false);
    }

    private void tooltip(GuiGraphicsExtractor g, Component text, int mx, int my) {
        if (!dragging && menu.getCarried().isEmpty())
            g.setTooltipForNextFrame(client.font, client.font.split(text, Math.min(210, client.getWindow().getGuiScaledWidth() / 2 - 18)), mx, my);
    }
}
