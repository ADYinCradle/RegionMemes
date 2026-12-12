package dev.beatjapgun.checks;

import com.mojang.blaze3d.platform.InputConstants;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.EmplacementCrew;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementPart;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.emplaced.client.EmplacementClient;
import dev.beatjapgun.emplaced.client.EmplacementModel;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.locale.Language;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.client.settings.KeyModifier;
import net.neoforged.neoforge.common.NeoForge;

final class EmplacementClientChecks {
    static BlockPos center;
    private static int fov;
    private static InputConstants.Key use, shift;
    private static KeyModifier useModifier, shiftModifier;
    static final List<String> VIEWS = List.of("maxim_type24", "type92_hmg", "mortar_82", "deployed");

    static void arrange(Minecraft client) {
        EmplacementModelChecks.verify(client);
        AimOverlayChecks.resources(client);
        for (var key : List.of("place", "blocked", "deploying", "enter", "occupied", "leave", "no_room",
                "status", "distance", "ready", "range", "unloaded", "reload", "loading", "assist", "supplied"))
            if (!Language.getInstance().has("emplaced.beatjapgun." + key)) throw new AssertionError("Missing prompt " + key);

        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        center = client.player.blockPosition().north(3);
        client.player.setYRot(180);
        client.player.setXRot(28);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            for (var pos : List.of(center, center.east(2), center.west(2)))
                level.setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
            level.setBlockAndUpdate(center.west(2), BuiltInRegistries.BLOCK.getValue(Armory.id("type92_hmg")).defaultBlockState());
            level.setBlockAndUpdate(center.east(2), BuiltInRegistries.BLOCK.getValue(Armory.id("mortar_82")).defaultBlockState());
            var mortar = (EmplacementBlockEntity) level.getBlockEntity(center.east(2));
            var kit = mortar.equipment();
            kit.set(Emplacements.ROUNDS.get(), 1);
            mortar.deploy(kit);
            var row = center.north(14);
            for (var pos : BlockPos.betweenClosed(row.offset(-5, -1, -1), row.offset(5, -1, 1)))
                level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
            float yaw = player.getYRot();
            player.setYRot(-90);
            deploy(player, row.west(3), Kind.TYPE92_INFANTRY_GUN, false);
            deploy(player, row.east(4), Kind.TYPE92_INFANTRY_GUN, true);
            player.setYRot(180);
            deploy(player, row, Kind.BARREL_PROJECTOR, false);
            AimOverlayChecks.place(player, center);
            player.setYRot(yaw);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("maxim_type24"))));
        });
    }

    private static BlockPlaceContext placement(Player player, BlockPos at, ItemStack stack) {
        var hit = new BlockHitResult(Vec3.atBottomCenterOf(at), Direction.UP, at.below(), false);
        return new BlockPlaceContext(player, InteractionHand.MAIN_HAND, stack, hit);
    }

    static void deploy(Player player, BlockPos at, Kind kind, boolean captured) {
        var stack = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(kind.id())));
        if (captured) stack.set(DataComponents.ITEM_MODEL, EmplacementBlockEntity.BALU_MODEL);
        if (kind == Kind.BARREL_PROJECTOR || !kind.indirect()) stack.set(Emplacements.ROUNDS.get(), 1);
        if (!((EmplacementItem) stack.getItem()).place(placement(player, at, stack)).consumesAction())
            throw new AssertionError("Could not place " + kind);
    }

    static boolean previewReady(Minecraft client) {
        var stack = client.player.getMainHandItem();
        if (!(stack.getItem() instanceof EmplacementItem item)
                || !(client.hitResult instanceof BlockHitResult hit) || !hit.getBlockPos().equals(center.below())
                || !(client.level.getBlockEntity(center.east(2)) instanceof EmplacementBlockEntity)) return false;
        var open = EmplacementClient.preview(item, new BlockPlaceContext(client.player, InteractionHand.MAIN_HAND, stack, hit));
        var occupied = center.east(2);
        var blocked = new BlockHitResult(Vec3.atBottomCenterOf(occupied), Direction.UP, occupied.below(), false);
        var red = EmplacementClient.preview(item, new BlockPlaceContext(client.player, InteractionHand.MAIN_HAND, stack, blocked));
        if (!open.allowed() || !open.pos().equals(center) || red.allowed() || !open.pose().equals(red.pose())
                || !open.pose().equals(EmplacementModel.of(Kind.MAXIM_TYPE24, null).rest(Direction.SOUTH, false)))
            throw new AssertionError("Expected a green preview on open ground and red in an occupied cell");
        return true;
    }

    static boolean placed(Minecraft client) {
        client.player.setXRot(18);
        if (!(client.level.getBlockEntity(center) instanceof EmplacementBlockEntity station)
                || !station.ready() || !client.player.getMainHandItem().isEmpty()) return false;
        var prompt = EmplacementClient.prompt(client, station).getString();
        if (!prompt.contains(client.options.keyShift.getTranslatedKeyMessage().getString())
                || !prompt.contains(client.options.keyUse.getTranslatedKeyMessage().getString()))
            throw new AssertionError("Missing bindings in seat prompt " + prompt);
        return true;
    }

    static void narrow(Minecraft client) {
        var options = client.options;
        use = options.keyUse.getKey();
        shift = options.keyShift.getKey();
        useModifier = options.keyUse.getKeyModifier();
        shiftModifier = options.keyShift.getKeyModifier();
        options.keyUse.setKeyModifierAndCode(KeyModifier.CONTROL, InputConstants.Type.KEYBOARD.getOrCreate(InputConstants.KEY_PRINTSCREEN));
        options.keyShift.setKeyModifierAndCode(KeyModifier.ALT, InputConstants.Type.KEYBOARD.getOrCreate(InputConstants.KEY_SCROLLLOCK));
        client.getWindow().setWindowed(656, 500);
    }

    static void checkWrap(Minecraft client) {
        int width = client.getWindow().getGuiScaledWidth();
        var prompt = EmplacementClient.prompt(client, (EmplacementBlockEntity) client.level.getBlockEntity(center));
        var lines = EmplacementClient.lines(client, prompt, width);
        if (lines.size() < 2 || lines.stream().anyMatch(line -> client.font.width(line) > width - 24))
            throw new AssertionError("Long bindings must wrap inside the narrow window: " + prompt.getString());
    }

    static void restore(Minecraft client) {
        client.options.keyUse.setKeyModifierAndCode(useModifier, use);
        client.options.keyShift.setKeyModifierAndCode(shiftModifier, shift);
        KeyMapping.resetMapping();
        client.getWindow().setWindowed(1280, 720);
        client.gui.hud.toggle();
        fov = client.options.fov().get();
        client.options.fov().set(36);
    }

    static String focus(Minecraft client, int index, boolean first) {
        var view = VIEWS.get(index);
        if (index < 3) {
            var pos = List.of(center, center.west(2), center.east(2)).get(index);
            client.player.lookAt(Anchor.EYES, Vec3.atCenterOf(pos));
        } else if (first) {
            var row = center.north(14);
            var normal = EmplacementPart.stationAt(client.level, row.west(4));
            var captured = EmplacementPart.stationAt(client.level, row.east(5));
            var drum = EmplacementPart.stationAt(client.level, row.south().east());
            if (normal == null || captured == null || drum == null || drum.rounds() != 1
                    || !Armory.id("type92_infantry_gun").equals(normal.itemModel())
                    || !EmplacementBlockEntity.BALU_MODEL.equals(captured.itemModel()))
                throw new AssertionError("Side cells did not resolve the deployed models and payload");
            var kit = captured.equipment();
            var preview = EmplacementClient.preview((EmplacementItem) kit.getItem(), placement(client.player, row, kit));
            if (preview.allowed() || preview.setupTicks() != 60
                    || preview.pose().model() != EmplacementModel.of(captured.kind, captured.itemModel()))
                throw new AssertionError("Occupied 3x3 preview lost the configured delay or captured model");
            var focus = Vec3.atBottomCenterOf(row).add(.5, .75, 0);
            client.options.fov().set(36);
            camera(client, focus.add(-1.5, 3.5, 9.5), focus);
        }
        return "emplacement-" + view + ".png";
    }

    static void enter(Minecraft client) {
        AimOverlayChecks.begin(client, 2);
        client.setCameraEntity(client.player);
        client.gui.hud.toggle();
        client.options.fov().set(fov);
        client.player.setYRot(180);
        client.player.setXRot(18);
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            player.getInventory().setItem(12, Armory.RIFLE_AMMO.toStack(3));
            player.level().setBlockAndUpdate(center.south(12).above(), Blocks.TARGET.defaultBlockState());
        });
    }

    static boolean loaded(Minecraft client) {
        if (!(client.player.getVehicle() instanceof EmplacementSeat)) return false;
        var station = (EmplacementBlockEntity) client.level.getBlockEntity(center);
        if (station.rounds() != 3) return false;
        client.player.lookAt(Anchor.EYES, Vec3.atCenterOf(center.south(12).above()));
        client.options.keyUse.setDown(true);
        if (Math.abs(NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(client.player, 1, 1)).getNewFovModifier() - .5F) > .001)
            throw new AssertionError("Missing emplacement zoom");
        return true;
    }

    static boolean fired(Minecraft client) {
        var station = (EmplacementBlockEntity) client.level.getBlockEntity(center);
        return station.rounds() == 0 && station.lastShot() > 0;
    }

    static void enterMortar(Minecraft client) {
        client.options.keyAttack.setDown(false);
        client.options.keyUse.setDown(false);
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            var pos = center.east(2);
            // Clear the model comparison before the impact check can scatter its contents.
            var row = center.north(14);
            for (var at : List.of(row.west(3), row, row.east(4))) level.removeBlock(at, false);
            level.setBlockAndUpdate(pos.north(14).below(), Blocks.RED_SANDSTONE.defaultBlockState());
            player.stopRiding();
            var start = Vec3.atBottomCenterOf(pos.south());
            player.teleportTo(start.x, start.y, start.z);
            ((EmplacementBlockEntity) level.getBlockEntity(pos)).interact(player);
        });
    }

    static boolean mortarReady(Minecraft client) {
        var pos = center.east(2);
        if (!(client.player.getVehicle() instanceof EmplacementSeat seat) || !seat.blockPosition().equals(pos)) return false;
        client.player.lookAt(Anchor.EYES, Vec3.atBottomCenterOf(pos.north(14)));
        return true;
    }

    static void seatCamera(Minecraft client, boolean profile) {
        client.options.fov().set(profile ? 57 : 33);
        var base = Vec3.atBottomCenterOf(center.east(2));
        var eye = profile ? base.add(-1.9, 2.32, 0) : base.add(3.6, 1.45, -1.9);
        camera(client, eye.add(0, -EntityTypes.ARMOR_STAND.getDimensions().eyeHeight(), 0), base.add(0, .93, .34));
    }

    static void checkStanding(Minecraft client) {
        var player = client.player;
        var renderer = client.getEntityRenderDispatcher().getRenderer(player);
        var state = (AvatarRenderState) renderer.createRenderState(player, 1);
        if (state.isPassenger) throw new AssertionError("Mounted player still renders with raised legs");
    }

    static void exitView(Minecraft client) {
        seatCamera(client, false);
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> server.getPlayerList().getPlayer(id).stopRiding());
    }

    static boolean mortarFired(Minecraft client) {
        return ((EmplacementBlockEntity) client.level.getBlockEntity(center.east(2))).lastShot() > 0;
    }

    static void impactView(Minecraft client) {
        var ground = Vec3.atBottomCenterOf(center.east(2).north(14));
        camera(client, ground.add(5, 1.6, 5), ground.add(0, .9, 0));
    }

    static void camera(Minecraft client, Vec3 pos, Vec3 focus) {
        var camera = new ArmorStand(client.level, pos.x, pos.y, pos.z);
        camera.lookAt(Anchor.EYES, focus);
        camera.setOldPosAndRot();
        client.setCameraEntity(camera);
    }

    static void clear(Minecraft client) {
        client.setCameraEntity(client.player);
        client.options.fov().set(fov);
        client.gui.hud.toggle();
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            AimOverlayChecks.clear(server.overworld(), center);
            server.overworld().removeBlock(center.south(12).above(), false);
            for (var pos : List.of(center, center.east(2), center.west(2))) server.overworld().removeBlock(pos, false);
            var start = Vec3.atBottomCenterOf(center.south(3));
            server.getPlayerList().getPlayer(id).teleportTo(start.x, start.y, start.z);
        });
    }

    static boolean backAtStart(Minecraft client) {
        return !client.player.isPassenger() && client.player.blockPosition().equals(center.south(3));
    }

    static void selectGuard(Minecraft client) {
        client.player.lookAt(Anchor.EYES, Vec3.atCenterOf(center));
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            level.setBlockAndUpdate(center, BuiltInRegistries.BLOCK.getValue(Armory.id("maxim_type24"))
                    .defaultBlockState().setValue(HorizontalDirectionalBlock.FACING, Direction.EAST));
            var type = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.parse("beatjap:nationalist_soldier")).orElseThrow();
            var guard = type.create(level, EntitySpawnReason.LOAD);
            var tag = new CompoundTag();
            tag.putString("unit", "beatjap:guo_private");
            tag.store("owner", UUIDUtil.CODEC, id);
            guard.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
            guard.snapTo(Vec3.atBottomCenterOf(center).add(-1.8, 0, .8), -30, 0);
            level.addFreshEntity(guard);
            player.setShiftKeyDown(true);
            player.interactOn(guard, InteractionHand.MAIN_HAND, Vec3.ZERO);
            player.setShiftKeyDown(false);
        });
    }

    static boolean guardReady(Minecraft client, boolean arrived) {
        if (!(client.hitResult instanceof BlockHitResult hit) || !hit.getBlockPos().equals(center)
                || !(client.level.getBlockEntity(center) instanceof EmplacementBlockEntity station)
                || (arrived ? !station.guarded() : !EmplacementCrew.selecting(client.player))) return false;
        var prompt = EmplacementClient.prompt(client, station).getString();
        if (client.player.isPassenger() || !prompt.contains(arrived ? "士兵驻守中" : "派士兵驻守阵位"))
            throw new AssertionError("Expected Chinese recruit prompt, got " + prompt);
        return true;
    }
}
