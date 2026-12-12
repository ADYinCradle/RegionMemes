package dev.beatjap.fortification;

import dev.beatjap.Beatjap;
import net.minecraft.client.Minecraft;
import net.minecraft.core.Direction;
import net.minecraft.gizmos.GizmoStyle;
import net.minecraft.gizmos.Gizmos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ExtractBlockOutlineRenderStateEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class SitePreview {
    private static final GizmoStyle CLEAR = GizmoStyle.strokeAndFill(0xE268FF96, 2, 0x483EDC77);
    private static final GizmoStyle BLOCKED = GizmoStyle.strokeAndFill(0xE8FF736A, 2, 0x48EB4038);
    private static final GizmoStyle CONFLICT = GizmoStyle.strokeAndFill(0xFFFFD25C, 4, 0x66FF852A);
    private static final GizmoStyle PAD = GizmoStyle.strokeAndFill(0xFF9DEBFF, 2, 0x4835C8EE);
    private static @Nullable Component hint;
    private static int color;

    private SitePreview() {}

    @SubscribeEvent
    public static void outline(ExtractBlockOutlineRenderStateEvent event) {
        var client = Minecraft.getInstance();
        var player = client.player;
        if (client.gui.screen() != null || client.gui.hud.isHidden() || player.isSpectator()
                || event.getHitResult().getDirection() != Direction.UP) return;
        var stack = player.getMainHandItem();
        if (!(stack.getItem() instanceof SiteBlueprintItem)) stack = player.getOffhandItem();
        if (!(stack.getItem() instanceof SiteBlueprintItem blueprint)) return;

        var origin = event.getBlockPos().above();
        var plan = blueprint.plan(player);
        var problem = SiteBlueprintItem.check(player, stack, origin, plan);
        var style = problem == null ? CLEAR : BLOCKED;
        for (var cell : plan.blocks()) {
            var pos = origin.offset(cell.offset());
            var shape = cell.state().getShape(event.getLevel(), pos);
            Gizmos.cuboid(shape.bounds().move(pos).deflate(0.008), style);
        }
        for (var offset : plan.reserved()) {
            var corner = Vec3.atLowerCornerOf(origin.offset(offset)).add(0.02, 0.02, 0.02);
            Gizmos.rect(corner, corner.add(0.96, 0, 0.96), Direction.UP, PAD);
        }
        var entry = Vec3.atBottomCenterOf(origin.offset(plan.entry())).add(0, 0.04, 0);
        Gizmos.arrow(entry.relative(player.getDirection(), -0.4), entry.relative(player.getDirection(), 0.65), 0xFFFFFFFF, 3);
        if (problem != null && problem.obstruction() != null) {
            Gizmos.cuboid(problem.obstruction(), 0.012F, CONFLICT).setAlwaysOnTop();
        }
        event.setCanceled(true);
        hint = problem == null ? Component.translatable("site.beatjap.ready") : problem.message();
        color = problem == null ? 0xFFA0FFAB : 0xFFFFA79F;
    }

    @SubscribeEvent
    public static void hint(RenderGuiEvent.Post event) {
        if (hint == null) return;
        var graphics = event.getGuiGraphics();
        var font = Minecraft.getInstance().font;
        int x = graphics.guiWidth() / 2;
        int y = 12;
        for (var line : font.split(hint, graphics.guiWidth() - 30)) {
            int radius = font.width(line) / 2 + 6;
            graphics.fill(x - radius, y - 3, x + radius, y + 10, 0xCE101010);
            graphics.centeredText(font, line, x, y, color);
            y += 13;
        }
        hint = null;
    }
}
