package dev.beatjap.skill.client;

import dev.beatjap.Beatjap;
import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillMenu;
import dev.beatjap.skill.SkillProgress;
import java.util.Arrays;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.CommonComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class SkillScreen extends AbstractContainerScreen<SkillMenu> {
    private static final int INK = 0xFF372D21;
    private static final int GREEN = 0xFF395032;
    private static final int RED = 0xFF8B3624;
    private static final int RULE = 0xFFC4AA79;
    private static final Skill[] ORDER = { Skill.HEALTH, Skill.RESISTANCE, Skill.SPEED, Skill.MELEE_DAMAGE,
            Skill.GUN_DAMAGE, Skill.RELOAD, Skill.STEADINESS, Skill.SUPPRESSION };
    private static final boolean HAS_INACTIVE_SKILLS = Arrays.stream(ORDER).anyMatch(skill -> !skill.active);
    private final Player player;
    private SkillProgress progress;
    private boolean confirming;

    private SkillScreen(SkillMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title, 310, 226);
        player = inventory.player;
    }

    @SubscribeEvent
    public static void register(RegisterMenuScreensEvent event) {
        event.register(SkillMenu.TYPE.get(), SkillScreen::new);
    }

    private static Component label(String key, Object... args) {
        return Component.translatable("skill.beatjap." + key, args);
    }

    @Override
    protected void init() {
        super.init();
        progress = SkillProgress.get(player);
        confirming = menu.confirming();
        for (int i = 0; i < ORDER.length; i++) {
            int x = leftPos + 13 + (i / 4) * 150;
            int y = topPos + 41 + (i % 4) * 31;
            addRenderableWidget(new Entry(x, y, ORDER[i]));
        }
        int x = leftPos + 163;
        int y = topPos + 194;
        var reset = addRenderableWidget(Button.builder(confirming ? CommonComponents.GUI_CANCEL : label("reset"),
                button -> send(confirming ? SkillMenu.CANCEL : SkillMenu.REQUEST)).bounds(x, y, 64, 20).build());
        reset.active = progress.spent() > 0;
        addRenderableWidget(Button.builder(confirming ? label("confirm") : CommonComponents.GUI_DONE, button -> {
            if (confirming) send(SkillMenu.CONFIRM);
            else onClose();
        }).bounds(x + 68, y, 65, 20).build());
    }

    private void send(int button) {
        minecraft.gameMode.handleInventoryButtonClick(menu.containerId, button);
    }

    @Override
    protected void containerTick() {
        if (progress != SkillProgress.get(player) || confirming != menu.confirming()) rebuildWidgets();
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor g, int mouseX, int mouseY, float a) {
        extractTransparentBackground(g);
        int x = leftPos;
        int y = topPos;
        g.fill(x, y, x + imageWidth, y + imageHeight, 0xFF593B2B);
        g.outline(x + 2, y + 2, imageWidth - 4, imageHeight - 4, 0xFF936C47);
        g.fill(x + 5, y + 6, x + 305, y + 222, 0xFFB59B71);
        g.fillGradient(x + 5, y + 4, x + 305, y + 219, 0xFFFFF5D9, 0xFFEBDAB4);
        g.fill(x + 151, y + 4, x + 159, y + 219, 0x2062482E);
        g.fill(x + 154, y + 4, x + 156, y + 219, 0xFFB69B68);
        for (int start = x + 13; start < x + imageWidth; start += 150) {
            g.horizontalLine(start, start + 132, y + 37, RULE);
            g.horizontalLine(start, start + 132, y + 166, RULE);
        }
    }

    @Override
    protected void extractLabels(GuiGraphicsExtractor g, int mouseX, int mouseY) {
        g.text(font, title, 16, 11, GREEN, false);
        g.text(font, label("xp", progress.experience()), 16, 24, INK, false);
        g.text(font, label("points", progress.earned(), progress.available()), 166, 11, GREEN, false);
        g.text(font, progress.earned() == SkillProgress.LIMIT ? label("max") : label("next", progress.toNext()),
                166, 24, INK, false);
        if (HAS_INACTIVE_SKILLS) g.text(font, label("pending"), 16, 172, RED, false);
        g.text(font, label("star"), 16, 190, INK, false);
        g.text(font, label("ingots"), 16, 202, INK, false);
        g.text(font, label(confirming ? "question" : "refund", progress.spent()), 166, 172, confirming ? RED : INK, false);
        if (menu.missingMaterials()) g.text(font, label("missing"), 166, 183, RED, false);
    }

    private static String value(Skill skill, int points) {
        int bonus = skill.bonus(points);
        String reduction = points == 0 ? "0%" : "-" + bonus + "%";
        return switch (skill) {
            case HEALTH -> Integer.toString(20 + bonus);
            case MELEE_DAMAGE -> points == 0 ? "0" : "+" + bonus;
            case SPEED, GUN_DAMAGE -> points == 0 ? "0%" : "+" + bonus + "%";
            case STEADINESS -> points == 0 ? "0%/0%" : reduction + "/-" + Skill.spreadReduction(points) + "%";
            default -> reduction;
        };
    }

    private final class Entry extends Button {
        private final Skill skill;
        private final int points;
        private final String values;

        Entry(int x, int y, Skill skill) {
            super(x, y, 133, 28, label(skill.getSerializedName()), button -> send(skill.ordinal()), DEFAULT_NARRATION);
            this.skill = skill;
            if (skill == Skill.SUPPRESSION && skill.active) setTooltip(Tooltip.create(label("suppression.hint")));
            points = progress.points(skill);
            active = !confirming && points < Skill.LIMIT && progress.available() > 0;
            String arrow = skill == Skill.STEADINESS ? "→" : " → ";
            values = value(skill, points) + (points == Skill.LIMIT ? "" : arrow + value(skill, points + 1));
        }

        @Override
        protected void extractContents(GuiGraphicsExtractor g, int mouseX, int mouseY, float a) {
            int x = getX();
            int y = getY();
            boolean focus = active && isHoveredOrFocused();
            g.fill(x, y, x + width, y + height, focus ? 0x404C782B : 0x105E4018);
            if (focus) g.outline(x, y, width, height, GREEN);
            g.text(font, message, x + 4, y + 4, INK, false);
            if (!skill.active) g.text(font, "*", x + 6 + font.width(message), y + 4, RED, false);
            for (int i = 0; i < Skill.LIMIT; i++) {
                int left = x + 100 + i * 8;
                g.fill(left, y + 5, left + 6, y + 11, i < points ? GREEN : RULE);
            }
            g.text(font, values, x + 4, y + 16, GREEN, false);
        }
    }
}
