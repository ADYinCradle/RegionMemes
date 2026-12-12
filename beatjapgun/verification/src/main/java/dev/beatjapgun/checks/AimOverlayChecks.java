package dev.beatjapgun.checks;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.client.AimOverlay;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.EmplacementSeat;
import java.util.HashSet;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.client.settings.KeyModifier;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class AimOverlayChecks {
    private enum View { KEYS, TYPE94, PAK36, OVER, MORTAR }
    private static View view;
    private static BlockPos center;
    private static int frames, scale;
    private static String language;
    private static InputConstants.Key reload;
    private static KeyModifier modifier;
    private static boolean replaced;

    static void resources(Minecraft client) {
        var images = new HashSet<Identifier>();
        for (var kind : Kind.values()) {
            var id = AimOverlay.mountedTexture(kind);
            if (kind.indirect() != id.getPath().contains("/arc/") ||
                    !kind.indirect() && !id.getPath().endsWith("/direct/" + kind.id() + ".png"))
                throw new AssertionError("Wrong sight for " + kind + ": " + id);
            images.add(id);
        }
        if (images.size() != 10) throw new AssertionError("Expected four direct sights and six rails");
        for (var path : List.of("aim/hand/iron_sight", "aim/hand/scope_rim", "aim/hand/scope_lines",
                "sprites/hud/scope_tab_on", "sprites/hud/scope_tab_off", "aim/arc/slide_normal",
                "aim/arc/slide_over", "aim/arc/mark_normal", "aim/arc/mark_over"))
            images.add(Armory.id("textures/gui/" + path + ".png"));
        for (var id : images)
            if (client.getResourceManager().getResource(id).isEmpty()) throw new AssertionError("Missing " + id);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = true)
    public static void layer(RenderGuiLayerEvent.Pre event) {
        if (VanillaGuiLayers.CROSSHAIR.equals(event.getName())) replaced = event.isCanceled();
    }

    static void crosshair(boolean expected) {
        if (replaced != expected) throw new AssertionError("Unexpected crosshair replacement: " + replaced + " at " + view);
    }

    static void begin(Minecraft client, int size) {
        language = client.getLanguageManager().getSelected();
        IndustryClientChecks.language(client, "zh_cn");
        scale = client.options.guiScale().get();
        client.options.guiScale().set(size);
    }

    static void restore(Minecraft client) {
        if (client.getWindow().getWidth() == 656) client.getWindow().setWindowed(1280, 720);
        client.options.guiScale().set(scale);
        IndustryClientChecks.language(client, language);
    }

    private static Iterable<BlockPos> wall(BlockPos origin) {
        return BlockPos.betweenClosed(origin.offset(4, 0, 12), origin.offset(16, 6, 12));
    }

    static void place(Player player, BlockPos origin) {
        for (var pos : wall(origin)) {
            var block = pos.getY() == origin.getY() + 6 ? Blocks.STONE_BRICKS : Blocks.SNOW_BLOCK;
            player.level().setBlockAndUpdate(pos, block.defaultBlockState());
        }
        EmplacementClientChecks.deploy(player, origin.east(8), Kind.TYPE94_37MM_AT_GUN, false);
        EmplacementClientChecks.deploy(player, origin.east(12), Kind.PAK36, false);
    }

    static void clear(Level level, BlockPos origin) {
        for (var pos : wall(origin)) level.removeBlock(pos, false);
        level.removeBlock(origin.east(8), false);
        level.removeBlock(origin.east(12), false);
    }

    static void start(Minecraft client) {
        center = client.player.getVehicle().blockPosition();
        client.options.keyAttack.setDown(false);
        client.options.keyUse.setDown(false);
        var key = KeyMapping.get(Armory.RELOAD_KEY);
        reload = key.getKey();
        modifier = key.getKeyModifier();
        key.setKeyModifierAndCode(KeyModifier.CONTROL, InputConstants.Type.KEYBOARD.getOrCreate(InputConstants.KEY_PRINTSCREEN));
        client.getWindow().setWindowed(656, 500);
        client.gui.hud.toggle();
        view = View.KEYS;
    }

    private static void enter(Minecraft client, BlockPos pos) {
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            player.stopRiding();
            var start = Vec3.atBottomCenterOf(pos.north());
            player.teleportTo(start.x, start.y, start.z);
            ((EmplacementBlockEntity) player.level().getBlockEntity(pos)).interact(player);
        });
    }

    static boolean ready(Minecraft client) {
        boolean narrow = view == View.KEYS || view == View.TYPE94 || view == View.OVER;
        if (client.getWindow().getWidth() != (narrow ? 656 : 1280) || client.getWindow().getGuiScale() != 2) return false;
        if (!(client.player.getVehicle() instanceof EmplacementSeat seat)) return false;
        var pos = seat.blockPosition();
        switch (view) {
            case KEYS -> {
                if (++frames == 6) {
                    crosshair(false);
                    client.gui.hud.toggle();
                    client.options.setCameraType(CameraType.THIRD_PERSON_BACK);
                } else if (frames == 12) {
                    crosshair(false);
                    client.options.setCameraType(CameraType.FIRST_PERSON);
                    client.gui.setScreen(new InventoryScreen(client.player));
                } else if (frames == 18) {
                    crosshair(false);
                    client.player.closeContainer();
                }
                if (frames < 30) return false;
                crosshair(true);
            }
            case TYPE94, PAK36 -> {
                if (!pos.equals(center.east(view == View.TYPE94 ? 8 : 12))) return false;
                client.player.lookAt(Anchor.EYES, Vec3.atCenterOf(pos.south(12).above(3)));
                client.options.keyAttack.setDown(true);
                if (++frames < 24) return false;
                var station = (EmplacementBlockEntity) client.level.getBlockEntity(pos);
                if (!EmplacementAim.trace(client.player, station).valid() || station.rounds() != 1 || station.lastShot() > 0)
                    throw new AssertionError("Expected valid preview without automatic fire: " + station.kind);
                crosshair(true);
            }
            case OVER, MORTAR -> {
                if (!EmplacementClientChecks.mortarReady(client)) return false;
                if (view == View.OVER) client.player.setXRot(-25);
                if (++frames < 12) return false;
                var station = (EmplacementBlockEntity) client.level.getBlockEntity(pos);
                if (EmplacementAim.trace(client.player, station).valid() != (view == View.MORTAR))
                    throw new AssertionError("Unexpected arc state " + view);
                crosshair(false);
            }
        }
        return true;
    }

    static String name() { return "aim-" + view.name().toLowerCase(java.util.Locale.ROOT) + ".png"; }

    static boolean advance(Minecraft client) {
        frames = 0;
        switch (view) {
            case KEYS -> {
                KeyMapping.get(Armory.RELOAD_KEY).setKeyModifierAndCode(modifier, reload);
                KeyMapping.resetMapping();
                enter(client, center.east(8));
            }
            case TYPE94 -> {
                client.getWindow().setWindowed(1280, 720);
                enter(client, center.east(12));
            }
            case PAK36 -> {
                client.getWindow().setWindowed(656, 500);
                EmplacementClientChecks.enterMortar(client);
            }
            case OVER -> client.getWindow().setWindowed(1280, 720);
            case MORTAR -> {
                restore(client);
                return false;
            }
        }
        view = View.values()[view.ordinal() + 1];
        return true;
    }

    static void iron(Minecraft client) {
        begin(client, 2);
        client.getWindow().setWindowed(656, 500);
        var pos = client.player.position().add(0, 0, -36);
        client.player.setYRot(180);
        client.player.setXRot(0);
        var server = client.getSingleplayerServer();
        server.execute(() -> server.overworld().addFreshEntity(new ArmorStand(server.overworld(), pos.x, pos.y, pos.z)));
    }
}
