package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillMenu;
import dev.beatjap.skill.SkillProgress;
import dev.beatjap.skill.client.SkillScreen;
import java.io.IOException;
import java.nio.file.Path;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.resources.language.ClientLanguage;
import net.minecraft.locale.Language;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.block.Blocks;

final class SkillClientCheck {
    private static Path report;
    private static int scale, ticks;
    private static Language previous;

    private SkillClientCheck() {}

    static void open(Minecraft client, Path path) {
        report = path;
        previous = Language.getInstance();
        scale = 1;
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayers().getFirst();
            var level = player.level();
            var pos = player.blockPosition().east();
            level.setBlockAndUpdate(pos, Blocks.CRAFTING_TABLE.defaultBlockState());
            var soldier = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.STRUCTURE);
            soldier.snapTo(pos.above(), 0, 0);
            soldier.setSpawnUnit(Identifier.parse("beatjap:ri_division"));
            level.addFreshEntity(soldier);
            soldier.hurtServer(level, level.damageSources().playerAttack(player), 100);
            SkillCheck.useTable(player, pos);
        });
    }

    static void tick(Minecraft client) {
        if (scale == 0 || !(client.gui.screen() instanceof SkillScreen screen)) return;
        var progress = SkillProgress.get(client.player);
        if (progress.experience() != 100 || scale == 2 && (!screen.getMenu().confirming()
                || progress.points(Skill.HEALTH) != 1 || progress.points(Skill.STEADINESS) != 1)) return;
        if (ticks++ == 0) {
            client.gui.toastManager().clear();
            if (scale == 2) Language.inject(ClientLanguage.loadFrom(client.getResourceManager(), List.of("en_us", "zh_cn"), false));
            var window = client.getWindow();
            window.setGuiScale(scale);
            screen.resize(window.getGuiScaledWidth(), window.getGuiScaledHeight());
        }
        if (ticks != 8) return;
        int buttons = 0;
        for (var child : screen.children()) {
            if (child instanceof Button button) {
                buttons++;
                if (button.getX() < 0 || button.getY() < 0 || button.getRight() > screen.width || button.getBottom() > screen.height) {
                    throw new AssertionError("Skill button off screen at scale " + scale);
                }
            }
        }
        if (buttons != 10) throw new AssertionError("Missing skill book controls at scale " + scale);
        int captured = scale;
        scale = 0;
        Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
            try (image) {
                image.writeToFile(report.resolveSibling("skill-book-" + captured + ".png"));
                if (captured == 2) ClientChecks.finish(report);
            } catch (IOException problem) {
                throw new IllegalStateException(problem);
            }
            client.execute(() -> {
                if (captured == 1) {
                    int id = screen.getMenu().containerId;
                    client.gameMode.handleInventoryButtonClick(id, Skill.HEALTH.ordinal());
                    client.gameMode.handleInventoryButtonClick(id, Skill.STEADINESS.ordinal());
                    client.gameMode.handleInventoryButtonClick(id, SkillMenu.REQUEST);
                    scale = 2;
                    ticks = 0;
                } else {
                    Language.inject(previous);
                    client.stop();
                }
            });
        });
    }
}
