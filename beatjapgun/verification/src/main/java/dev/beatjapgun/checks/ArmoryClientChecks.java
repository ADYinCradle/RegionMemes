package dev.beatjapgun.checks;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.armory.client.WorkshopScreen;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.AmmoPressBlockEntity;
import dev.beatjapgun.industry.AmmoPressScreen;
import dev.beatjapgun.industry.LatheBlockEntity;
import dev.beatjapgun.industry.MachineLathe;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.industry.client.LatheScreen;
import dev.beatjapgun.industry.client.SteelFurnaceScreen;
import dev.beatjapgun.melee.MeleeItems;
import dev.beatjapgun.melee.OfficerSword;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.PowerGrid;
import dev.beatjapgun.power.WirePostBlock;
import dev.beatjapgun.power.WirePostBlockEntity;
import dev.beatjapgun.power.client.BatteryBoxScreen;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;
import java.util.List;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.UUID;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.SubmitNodeStorage;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.item.TrackingItemStackRenderState;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ProblemReporter;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.transfer.transaction.Transaction;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class ArmoryClientChecks {
    private enum Stage { TITLE, WORLD, POWER, EMPLACEMENT_PREVIEW, EMPLACEMENT, NARROW, CLOSEUP, ENTER, SEATED, ZOOM, BURST,
        AIM_VIEWS, MORTAR, IMPACT, EXIT_VIEW, DISMOUNT, ROPEWAY, SELECT_GUARD, GUARD, CREW_POSES,
        GENERATOR_FUEL, GENERATOR_AMBIENT, PROCESSOR, BATTERY, BATTERY_DAMAGED, FURNACE,
        PRESS_OPEN, PRESS_SELECTED, PRESS_OUTPUT, PRESS_MOTOR, LATHE, LATHE_SELECTED,
        OPEN, KITS, BLANKS, PREVIEW, BARE, SINGLE, FIT, BENCH_PICTURE, SCALED, TAKE, RETURN, LOAD, AIM, HOLD,
        HAND_PICTURE, INVENTORY_PICTURE, IRON_SIGHTS, IRON_VIEW, PISTOL, SHIELD, SHIELD_FIRE, SWORDS, SAVING }
    private static Stage stage = Stage.TITLE;
    private static Path report;
    private static String previousLanguage;
    private static final List<WeaponBody> PREVIEWS = List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE, WeaponBody.HANYANG_88);
    private static int ticks, frames, preview, previousScale, testScale;
    private static int closeup;
    private static BlockPos wireStart, wireEnd;
    private static byte[] fittedPixels, barePixels;
    private static int partPreview;
    private static final List<WorkshopModule> PARTS = List.of(WorkshopModule.BUDDY_PORTRAIT, WorkshopModule.EXTENDED_MAGAZINE,
            WorkshopModule.SCOPE, WorkshopModule.CALIBRATION_SCREW, WorkshopModule.QUICK_RELEASE,
            WorkshopModule.BAYONET, WorkshopModule.BIPOD, WorkshopModule.SLING);
    private static final int PREVIEW_BLANKS = WorkshopMenu.INVENTORY_START + 24;
    private static final int PISTOL_CALIBER = 1;
    private static final int LATHE_RECIPE = 5;
    private static final int PLATE_SAMPLE = 32;
    private static final int FIRST_PART = WorkshopMenu.HOTBAR_START + 1;
    private static final EnumMap<WorkshopModule, byte[]> singlePixels = new EnumMap<>(WorkshopModule.class);

    private static void placeWire(Minecraft client) {
        var models = client.getModelManager();
        var blockModels = models.getBlockStateModelSet();
        for (var item : List.of(WirePostBlock.ITEM, PowerCableBlock.ITEM, BatteryBoxBlock.ITEM,
                MachineLathe.ITEM, AmmoPressBlock.ITEM)) {
            if (models.getItemModel(item.getId()) instanceof MissingItemModel) throw new AssertionError("Missing " + item.getId());
        }
        for (var block : List.of(WirePostBlock.BLOCK.get(), PowerCableBlock.BLOCK.get(), BatteryBoxBlock.BLOCK.get(),
                MachineLathe.BLOCK.get(), AmmoPressBlock.BLOCK.get())) {
            for (var state : block.getStateDefinition().getPossibleStates()) {
                if (blockModels.get(state) == blockModels.missingModel()) throw new AssertionError("Missing model for " + state);
            }
        }
        var first = client.player.blockPosition().offset(-5, 1, 4);
        var second = first.east(10);
        wireStart = first;
        wireEnd = second;
        stage = Stage.POWER;
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var level = server.getPlayerList().getPlayer(id).level();
            for (var pos : List.of(first, second)) {
                level.setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
                level.setBlockAndUpdate(pos, WirePostBlock.BLOCK.get().defaultBlockState());
            }
            if (!PowerGrid.connectWire(level, first, second)) throw new AssertionError("Could not create the test wire");
        });
    }

    private static boolean checkWire(Minecraft client) {
        if (!(client.level.getBlockEntity(wireStart) instanceof WirePostBlockEntity post)
                || !(client.level.getBlockEntity(wireEnd) instanceof WirePostBlockEntity end)
                || !post.links().contains(wireEnd) || !end.links().contains(wireStart)) return false;
        var dispatcher = client.getBlockEntityRenderDispatcher();
        var renderer = dispatcher.getRenderer(post);
        if (renderer == null || !renderer.shouldRenderOffScreen()) throw new AssertionError("Missing off-screen wire renderer");
        var bounds = renderer.getRenderBoundingBox(post);
        if (!bounds.contains(Vec3.atCenterOf(wireStart)) || !bounds.contains(Vec3.atCenterOf(wireEnd)))
            throw new AssertionError("Wire culling bounds must span both posts");
        var state = renderer.createRenderState();
        renderer.extractRenderState(post, state, 0, client.player.getEyePosition(), null);
        var submits = new SubmitNodeStorage() {
            private boolean drewWire;

            @Override public void submitCustomGeometry(PoseStack poses, RenderType type,
                    SubmitNodeCollector.CustomGeometryRenderer geometry) {
                try (var buffer = new ByteBufferBuilder(2048)) {
                    var vertices = new BufferBuilder(buffer, type.primitiveTopology(), type.format());
                    geometry.render(poses.last(), vertices);
                    try (var mesh = vertices.buildOrThrow()) {
                        drewWire = mesh.drawState().vertexCount() > 0;
                    }
                }
            }
        };
        renderer.submit(state, new PoseStack(), submits, new CameraRenderState());
        if (!submits.drewWire) throw new AssertionError("The synced wire did not emit line geometry");
        return true;
    }

    private static void openSteelFurnace(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        stage = Stage.FURNACE;
        client.getWindow().setWindowed(656, 500);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var pos = player.blockPosition().offset(-1, 0, 0);
            var level = player.level();
            level.setBlockAndUpdate(pos, SteelFurnaceBlock.BLOCK.get().defaultBlockState());
            var furnace = (SteelFurnaceBlockEntity) level.getBlockEntity(pos);
            var data = furnace.saveWithoutMetadata(level.registryAccess());
            data.putString("CustomName", "第三车间北区长名称试验用炼钢炉（甲字一号）");
            furnace.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), data));
            furnace.setItem(SteelFurnaceBlockEntity.INPUT_LEFT, new ItemStack(Items.IRON_INGOT));
            furnace.setItem(SteelFurnaceBlockEntity.INPUT_RIGHT, new ItemStack(Items.COAL));
            furnace.setItem(SteelFurnaceBlockEntity.FUEL, new ItemStack(Items.CHARCOAL));
            player.openMenu(furnace);
        });
    }

    private static void openAmmoPress(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        stage = Stage.PRESS_OPEN;
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var pos = player.blockPosition().offset(-2, 0, 0);
            var level = player.level();
            level.setBlockAndUpdate(pos, AmmoPressBlock.BLOCK.get().defaultBlockState());
            var press = (AmmoPressBlockEntity) level.getBlockEntity(pos);
            press.setItem(AmmoPressBlockEntity.CASES, Armory.CARTRIDGE_CASE.toStack(16));
            press.setItem(AmmoPressBlockEntity.POWDER, new ItemStack(Items.GUNPOWDER, 3));
            press.setItem(AmmoPressBlockEntity.METAL, new ItemStack(Items.IRON_NUGGET, 2));
            player.openMenu(press);
        });
    }

    private static void openLathe(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        stage = Stage.LATHE;
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var pos = player.blockPosition().offset(2, 0, 0);
            var level = player.level();
            level.setBlockAndUpdate(pos, MachineLathe.BLOCK.get().defaultBlockState());
            try (var tx = Transaction.openRoot()) {
                level.getCapability(Capabilities.Energy.BLOCK, pos, null).insert(40, tx);
                tx.commit();
            }
            player.openMenu(level.getBlockState(pos).getMenuProvider(level, pos));
        });
    }

    private static void openWorkshop(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        stage = Stage.OPEN;
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            player.setGameMode(GameType.SURVIVAL);
            player.getInventory().setItem(0,new ItemStack(Armory.gun(WeaponBody.TYPE_100)));
            player.getInventory().setItem(17,Armory.PISTOL_AMMO.toStack(4));
            // Keep the inventory models visible next to their weapon set while previewing the CAD fittings.
            for (int i=0; i<PARTS.size(); i++) {
                player.getInventory().setItem(1+i,new ItemStack(Armory.module(PARTS.get(i))));
                player.getInventory().setItem(9+i,new ItemStack(Armory.module(PARTS.get(i))));
            }
            var chest = new ItemStack(Items.NETHERITE_CHESTPLATE);
            chest.setDamageValue(80);
            chest.set(ArmorPlates.PLATES.get(), List.of(new ArmorPlates.Plate(PlateTier.STEEL, 12)));
            player.getInventory().setItem(PLATE_SAMPLE, chest);
            for (var body : WeaponBody.values())
                player.getInventory().setItem(18+body.ordinal(),new ItemStack(Armory.gun(body)));
            for (int i=0; i<PREVIEWS.size(); i++)
                player.getInventory().setItem(33+i,new ItemStack(Armory.blank(PREVIEWS.get(i))));
            var pos = player.blockPosition().offset(1,0,0);
            var level = player.level();
            level.setBlockAndUpdate(pos,Armory.WORKSHOP.get().defaultBlockState());
            player.openMenu(level.getBlockState(pos).getMenuProvider(level,pos));
        });
    }

    @SubscribeEvent public static void tick(ClientTickEvent.Post event) {
        var client=Minecraft.getInstance();
        if (!client.isGameLoadFinished()) return;
        // Recipe toasts from the fresh test world would cover the workshop title in its screenshots.
        if (client.player != null) client.gui.toastManager().clear();
        if (++ticks>2400) throw new AssertionError("Armory client timed out at " + stage);
        if (stage == Stage.SAVING) return;
        if (stage == Stage.TITLE && client.gui.overlay() == null) {
            if (!EmplacementModelChecks.reloaded(client)) return;
            stage = Stage.WORLD;
            report = Path.of(System.getProperty("beatjapgun.checkReport"));
            client.options.pauseOnLostFocus = false;
            var settings = new LevelSettings("workshop", GameType.SURVIVAL,
                    new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true, WorldDataConfiguration.DEFAULT);
            client.createWorldOpenFlows().createFreshLevel("workshop-" + UUID.randomUUID(), settings,
                    WorldOptions.testWorldWithRandomSeed(), WorldPresets::createTestWorldDimensions, client.gui.screen());
            return;
        }
        var player=client.player;
        if (player==null || client.gameMode==null) return;
        switch (stage) {
            case WORLD -> {
                if (client.gui.screen() == null && client.getSingleplayerServer() != null) placeWire(client);
            }
            case POWER -> {
                if (!checkWire(client)) return;
                pass("power grid models and aerial wire geometry.");
                stage = Stage.EMPLACEMENT_PREVIEW;
                frames = 0;
                EmplacementClientChecks.arrange(client);
                pass("emplacement layers and textures after resource reload, facing, captured skin and payload motion.");
            }
            case EMPLACEMENT_PREVIEW -> {
                if (!EmplacementClientChecks.previewReady(client) || ++frames < 6) return;
                stage = Stage.SAVING;
                picture(client, "emplacement-preview.png", () -> {
                    KeyMapping.click(client.options.keyUse.getKey());
                    frames = 0;
                    stage = Stage.EMPLACEMENT;
                });
            }
            case EMPLACEMENT -> {
                if (!EmplacementClientChecks.placed(client) || ++frames < 6) return;
                stage = Stage.SAVING;
                picture(client, "emplacement-placed.png", () -> {
                    EmplacementClientChecks.narrow(client);
                    frames = 0;
                    stage = Stage.NARROW;
                });
            }
            case NARROW -> {
                if (client.getWindow().getWidth() != 656 || ++frames < 8) return;
                EmplacementClientChecks.checkWrap(client);
                stage = Stage.SAVING;
                picture(client, "emplacement-narrow.png", () -> {
                    EmplacementClientChecks.restore(client);
                    frames = 0;
                    stage = Stage.CLOSEUP;
                });
            }
            case CLOSEUP -> {
                var name = EmplacementClientChecks.focus(client, closeup, frames == 0);
                if (client.getWindow().getWidth() != 1280 || ++frames < 8) return;
                stage = Stage.SAVING;
                picture(client, name, () -> {
                    frames = 0;
                    if (++closeup < EmplacementClientChecks.VIEWS.size()) stage = Stage.CLOSEUP;
                    else {
                        pass("deployed 2x2 payload and 3x3 side cells, captured model sync and blocked preview.");
                        EmplacementClientChecks.enter(client);
                        stage = Stage.ENTER;
                    }
                });
            }
            case ENTER -> {
                if (++frames < 6) return;
                KeyMapping.click(client.options.keyUse.getKey());
                stage = Stage.SEATED;
            }
            case SEATED -> {
                if (!player.isPassenger()) return;
                // Queue between ticks, after the handheld listener drains this tick's input.
                client.schedule(() -> KeyMapping.click(KeyMapping.get(Armory.RELOAD_KEY).getKey()));
                frames = 0;
                stage = Stage.ZOOM;
            }
            case ZOOM -> {
                if (!EmplacementClientChecks.loaded(client) || ++frames < 10) return;
                AimOverlayChecks.crosshair(true);
                stage = Stage.SAVING;
                picture(client, "emplacement-seated.png", () -> {
                    client.options.keyAttack.setDown(true);
                    frames = 0;
                    stage = Stage.BURST;
                });
            }
            case BURST -> {
                if (!EmplacementClientChecks.fired(client)) return;
                if (++frames == 1) firePicture(client, "mounted");
                if (frames < 6) return;
                pass("emplacement models, placement preview and controls. Long bindings at 656x500, reload, zoom and automatic fire.");
                AimOverlayChecks.start(client);
                frames = 0;
                stage = Stage.AIM_VIEWS;
            }
            case AIM_VIEWS -> {
                if (!AimOverlayChecks.ready(client)) return;
                stage = Stage.SAVING;
                picture(client, AimOverlayChecks.name(), () ->
                        stage = AimOverlayChecks.advance(client) ? Stage.AIM_VIEWS : Stage.MORTAR);
            }
            case MORTAR -> {
                if (!EmplacementClientChecks.mortarReady(client)) return;
                if (++frames == 1) {
                    client.gui.hud.toggle();
                    EmplacementClientChecks.seatCamera(client, true);
                }
                if (frames == 8) picture(client, "seat-profile.png", () -> {});
                if (frames == 10) EmplacementClientChecks.seatCamera(client, false);
                if (frames < 18) return;
                EmplacementClientChecks.checkStanding(client);
                stage = Stage.SAVING;
                picture(client, "seat-stable.png", () -> {
                    KeyMapping.click(client.options.keyAttack.getKey());
                    frames = 0;
                    stage = Stage.IMPACT;
                });
            }
            case IMPACT -> {
                if (!EmplacementClientChecks.mortarFired(client)) return;
                if (++frames == 2) firePicture(client, "mortar");
                if (frames == 4) EmplacementClientChecks.impactView(client);
                if (frames == 7) firePicture(client, "dust");
                if (frames < 9) return;
                EmplacementClientChecks.exitView(client);
                frames = 0;
                stage = Stage.EXIT_VIEW;
            }
            case EXIT_VIEW -> {
                if (player.isPassenger() || ++frames < 12) return;
                stage = Stage.SAVING;
                picture(client, "seat-exit.png", () -> {
                    EmplacementClientChecks.clear(client);
                    stage = Stage.DISMOUNT;
                });
            }
            case DISMOUNT -> {
                if (!EmplacementClientChecks.backAtStart(client)) return;
                AimOverlayChecks.crosshair(false);
                pass("aim layers, HUD visibility, long binding, both single-shot direct views and arc states.");
                previousLanguage = client.getLanguageManager().getSelected();
                IndustryClientChecks.language(client, "zh_cn");
                RopewayClientChecks.arrange(client);
                stage = Stage.ROPEWAY;
            }
            case ROPEWAY -> {
                if (!RopewayClientChecks.ready(client)) return;
                stage = Stage.SAVING;
                picture(client, RopewayClientChecks.pictureName(), () -> {
                    if (RopewayClientChecks.advance(client)) {
                        stage = Stage.ROPEWAY;
                        return;
                    }
                    pass("ropeway models and Chinese two-span connection.");
                    if (ModList.get().isLoaded("beatjap")) {
                        frames = 0;
                        stage = Stage.SELECT_GUARD;
                        EmplacementClientChecks.selectGuard(client);
                    } else openFuel(client);
                });
            }
            case SELECT_GUARD -> {
                if (!EmplacementClientChecks.guardReady(client, false) || ++frames < 6) return;
                stage = Stage.SAVING;
                picture(client, "crew-select.png", () -> {
                    KeyMapping.click(client.options.keyUse.getKey());
                    frames = 0;
                    stage = Stage.GUARD;
                });
            }
            case GUARD -> {
                if (!EmplacementClientChecks.guardReady(client, true) || ++frames < 8) return;
                pass("Chinese guard order and occupied station after the recruit arrives.");
                stage = Stage.SAVING;
                picture(client, "code-crew-guard.png", () -> stage = Stage.CREW_POSES);
            }
            case GENERATOR_FUEL -> {
                if (!GeneratorClientChecks.fuelReady(client)) return;
                stage = Stage.SAVING;
                picture(client, "generator-fuel.png", () -> {
                    stage = Stage.GENERATOR_AMBIENT;
                    GeneratorClientChecks.openAmbient(client);
                });
            }
            case GENERATOR_AMBIENT -> {
                if (!GeneratorClientChecks.ambientReady(client)) return;
                pass("generator models, menus and rotating geometry. Wind 15/28/35 FE/t, water wheel 15 FE/t.");
                stage = Stage.SAVING;
                picture(client, "generator-ambient.png", () -> {
                    stage = Stage.PROCESSOR;
                    ProcessorClientChecks.open(client);
                });
            }
            case PROCESSOR -> {
                if (!ProcessorClientChecks.ready(client)) return;
                stage = Stage.SAVING;
                picture(client, ProcessorClientChecks.pictureName(), () -> {
                    if (ProcessorClientChecks.advance(client)) stage = Stage.PROCESSOR;
                    else {
                        pass("processor models, menus, gauges and batch results.");
                        frames = 0;
                        stage = Stage.BATTERY;
                        IndustryClientChecks.openBattery(client);
                    }
                });
            }
            case BATTERY -> {
                if (!(client.gui.screen() instanceof BatteryBoxScreen screen) || ++frames < 6) return;
                IndustryClientChecks.checkBattery(screen, false);
                IndustryClientChecks.checkChinese(screen);
                stage = Stage.SAVING;
                picture(client, "battery-full.png", () -> {
                    IndustryClientChecks.changeBattery(client);
                    frames = 0;
                    stage = Stage.BATTERY_DAMAGED;
                });
            }
            case BATTERY_DAMAGED -> {
                if (!(client.gui.screen() instanceof BatteryBoxScreen screen) || !screen.getMenu().damaged() || ++frames < 4) return;
                IndustryClientChecks.checkBattery(screen, true);
                pass("Chinese industrial menus, battery charge, redstone and damage sync.");
                stage = Stage.SAVING;
                picture(client, "battery-damaged.png", () -> openSteelFurnace(client));
            }
            case FURNACE -> {
                if (!(client.gui.screen() instanceof SteelFurnaceScreen screen) || client.getWindow().getWidth() != 656) return;
                var menu = screen.getMenu();
                if (menu.heat() <= 0 || menu.progress() < .2F) return;
                if (menu.getSlot(SteelFurnaceBlockEntity.OUTPUT).mayPlace(new ItemStack(Items.IRON_INGOT))
                        || client.getModelManager().getItemModel(SteelFurnaceBlock.ITEM.getId()) instanceof MissingItemModel)
                    throw new AssertionError("Steel furnace output slot or item model is invalid");
                pass("steel furnace screen, synced heat and progress.");
                stage = Stage.SAVING;
                picture(client, "steel-furnace-narrow.png", () -> {
                    client.getWindow().setWindowed(1280, 720);
                    frames = 0;
                    openAmmoPress(client);
                });
            }
            case PRESS_OPEN -> {
                if (!(client.gui.screen() instanceof AmmoPressScreen screen)) return;
                var choice = find(screen, Armory.PISTOL_AMMO.toStack().getHoverName());
                if (choice == null || find(screen, Armory.RIFLE_AMMO.toStack().getHoverName()) == null)
                    throw new AssertionError("Missing rifle or pistol ammo press choice");
                click(screen, 74, 53);
                stage = Stage.PRESS_SELECTED;
            }
            case PRESS_SELECTED -> {
                if (!(client.gui.screen() instanceof AmmoPressScreen screen) || screen.getMenu().selection() != PISTOL_CALIBER)
                    return;
                var action = find(screen, Component.translatable("container.beatjapgun.ammo_press.press"));
                if (action == null) throw new AssertionError("Missing ammo press action");
                if (!action.active || client.getWindow().getWidth() != 1280 || ++frames < 5) return;
                stage = Stage.SAVING;
                picture(client, "ammo-press.png", () -> {
                    click(screen, 149, 89);
                    stage = Stage.PRESS_OUTPUT;
                });
            }
            case PRESS_OUTPUT -> {
                if (!(client.gui.screen() instanceof AmmoPressScreen screen)) return;
                var output = screen.getMenu().getSlot(AmmoPressBlockEntity.OUTPUT).getItem();
                if (output.isEmpty()) return;
                if (!output.is(Armory.PISTOL_AMMO.get()) || output.getCount() != 32)
                    throw new AssertionError("Ammo press must sync 32 pistol rounds");
                pass("ammo press screen, selected pistol rounds and synced 32 rounds.");
                var server = client.getSingleplayerServer();
                var pos = player.blockPosition().west(2);
                server.execute(() -> {
                    var press = (AmmoPressBlockEntity) server.overworld().getBlockEntity(pos);
                    ProcessorChecks.charge(press, 4800);
                    press.setItem(0, Armory.STEEL_INGOT.toStack(3));
                    press.setItem(1, new ItemStack(Items.REDSTONE, 8));
                });
                click(screen, 94, 72);
                IndustryClientChecks.hover(client, screen, -12, 45);
                stage = Stage.PRESS_MOTOR;
            }
            case PRESS_MOTOR -> {
                if (!(client.gui.screen() instanceof AmmoPressScreen screen)) return;
                var menu = screen.getMenu();
                if (menu.selection() != AmmoPressChecks.HEAVY || menu.progress() < 72) return;
                var motor = find(screen, Component.translatable("ammo_press.beatjapgun.motor"));
                if (motor == null || motor.active || !motor.getMessage().getString().equals("仅电动")
                        || menu.energy() + menu.progress() * 30 != 4800)
                    throw new AssertionError("Heavy batch must sync the Chinese motor lock, energy and long cycle");
                pass("ammo press motor selection, power and progress.");
                stage = Stage.SAVING;
                picture(client, "code-emplaced-press.png", () -> openLathe(client));
            }
            case LATHE -> {
                if (!(client.gui.screen() instanceof LatheScreen screen)) return;
                var menu = screen.getMenu();
                if (menu.recipes().size() <= LATHE_RECIPE || menu.selectedRecipeIndex() >= 0)
                    throw new AssertionError("The lathe must open with its recipes and no selection");
                click(screen, 71, 70);
                frames = 0;
                stage = Stage.LATHE_SELECTED;
            }
            case LATHE_SELECTED -> {
                if (!(client.gui.screen() instanceof LatheScreen screen)
                        || screen.getMenu().selectedRecipeIndex() != LATHE_RECIPE) return;
                if (screen.getMenu().energy() != 40) throw new AssertionError("Missing lathe FE sync");
                var slot = screen.getMenu().getSlot(LatheBlockEntity.BLUEPRINT);
                IndustryClientChecks.hover(client, screen, slot.x + 8, slot.y + 8);
                if (++frames < 5 || screen.getHoveredSlot() != slot) return;
                pass("machine lathe screen, synced FE, recipes and server-confirmed selection.");
                stage = Stage.SAVING;
                picture(client, "lathe-slot.png", () -> {
                    IndustryClientChecks.hover(client, screen, -8, -8);
                    frames = 0;
                    openWorkshop(client);
                });
            }
            case OPEN -> {
                if (!(client.gui.screen() instanceof WorkshopScreen) || ++frames<6) return;
                var menu = (WorkshopMenu)player.containerMenu;
                if (menu.body()!=null || menu.slots.subList(1,WorkshopMenu.PLATING_FITTING).stream().anyMatch(s -> s.isActive()))
                    throw new AssertionError("Empty board must have no installation slots");
                if (!menu.getSlot(WorkshopMenu.PLATING_FITTING).isActive() || !menu.getSlot(WorkshopMenu.PLATING_MATERIAL).isActive())
                    throw new AssertionError("Plating inputs must be accessible without a gun");
                verifyModels(client);
                stage=Stage.SAVING;
                picture(client,"armory-workshop-empty.png",() -> {
                    press((WorkshopScreen)client.gui.screen(), Component.translatable("armory.beatjapgun.show_kits"));
                    WorkshopEmplacementClientChecks.arrange(client);
                    frames=0;
                    stage=Stage.KITS;
                });
            }
            case KITS -> {
                var screen = (WorkshopScreen)client.gui.screen();
                if (!screen.getMenu().showingKits() || client.getWindow().getWidth() != 656 || ++frames < 6) return;
                WorkshopEmplacementClientChecks.check(screen);
                stage = Stage.SAVING;
                picture(client, "code-emplaced-workshop.png", () -> {
                    press(screen, Component.translatable("armory.beatjapgun.show_blanks"));
                    WorkshopEmplacementClientChecks.restore(client);
                    stage = Stage.BLANKS;
                });
            }
            case BLANKS -> {
                var menu = (WorkshopMenu)player.containerMenu;
                if (!menu.showingBlanks() || client.getWindow().getWidth() != 1280 || !menu.getSlot(PREVIEW_BLANKS).hasItem()) return;
                pass("Chinese workshop kits at 656x500 and return to blanks.");
                move(client,PREVIEW_BLANKS,0);
                frames=0;
                stage=Stage.PREVIEW;
            }
            case PREVIEW -> {
                var menu=(WorkshopMenu)player.containerMenu;
                var body=PREVIEWS.get(preview);
                if (menu.body()!=body || ++frames<6) return;
                for (int i = 0; i < WorkshopMenu.MAX_SLOTS; i++)
                    if (menu.getSlot(WorkshopMenu.slotFor(i)).isActive() != (i < body.slotCount))
                        throw new AssertionError("Wrong socket shown for " + body);
                stage=Stage.SAVING;
                picture(client,"armory-workshop-"+body.id()+".png",() -> {
                    move(client,0,PREVIEW_BLANKS+preview);
                    if (++preview < PREVIEWS.size()) {
                        move(client,PREVIEW_BLANKS+preview,0);
                        frames=0;
                        stage=Stage.PREVIEW;
                    } else {
                        move(client,WorkshopMenu.HOTBAR_START,0);
                        frames=0;
                        stage=Stage.BARE;
                    }
                });
            }
            case BARE -> {
                var menu = (WorkshopMenu)player.containerMenu;
                if (menu.body()!=WeaponBody.TYPE_100 || ++frames<6) return;
                stage=Stage.SAVING;
                picture(client,"armory-workshop-type_100.png",() -> {
                    move(client,FIRST_PART,WorkshopMenu.slotFor(3));
                    frames=0;
                    stage=Stage.SINGLE;
                });
            }
            case SINGLE -> {
                var menu = (WorkshopMenu)player.containerMenu;
                var part = PARTS.get(partPreview);
                if (menu.fitting(3)!=part || ++frames<5) return;
                var model = menu.previewGun().get(DataComponents.CUSTOM_MODEL_DATA);
                if (!model.strings().get(1 + partPreview).equals("factory"))
                    throw new AssertionError("Wrong fitting model index for "+part);
                stage=Stage.SAVING;
                picture(client,"armory-fitting-"+part.getSerializedName()+".png",() -> {
                    move(client,WorkshopMenu.slotFor(3),FIRST_PART+partPreview);
                    if (++partPreview==PARTS.size()) stage=Stage.FIT;
                    else {
                        move(client,FIRST_PART+partPreview,WorkshopMenu.slotFor(3));
                        stage=Stage.SINGLE;
                    }
                    frames=0;
                });
            }
            case FIT -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.body()!=WeaponBody.TYPE_100) return;
                move(client,FIRST_PART+WorkshopModule.BUDDY_PORTRAIT.ordinal(),WorkshopMenu.slotFor(0));
                move(client,FIRST_PART+WorkshopModule.SCOPE.ordinal(),WorkshopMenu.slotFor(1));
                move(client,FIRST_PART+WorkshopModule.QUICK_RELEASE.ordinal(),WorkshopMenu.slotFor(2));
                move(client,FIRST_PART+WorkshopModule.EXTENDED_MAGAZINE.ordinal(),WorkshopMenu.slotFor(3));
                frames=0;
                stage=Stage.BENCH_PICTURE;
            }
            case BENCH_PICTURE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.fitting(1)!=WorkshopModule.SCOPE || menu.fittings().size()!=4 || ++frames<8) return;
                stage=Stage.SAVING;
                picture(client,"armory-workshop.png",() -> {
                    previousScale = client.options.guiScale().get();
                    testScale = client.getWindow().getGuiScale() == 2 ? 3 : 2;
                    client.options.guiScale().set(testScale);
                    frames = 0;
                    stage = Stage.SCALED;
                });
            }
            case SCALED -> {
                if (client.getWindow().getGuiScale()!=testScale || ++frames<6) return;
                stage = Stage.SAVING;
                picture(client,"armory-workshop-rescaled.png",() -> {
                    client.options.guiScale().set(previousScale);
                    press((WorkshopScreen)client.gui.screen(),Component.translatable("armory.beatjapgun.retrieve"));
                    stage=Stage.TAKE;
                });
            }
            case TAKE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                var result=menu.getCarried();
                if (!result.is(Armory.gun(WeaponBody.TYPE_100))) return;
                if (menu.body()!=null || GunLoadout.of(result).installed(1)!=WorkshopModule.SCOPE || GunLoadout.of(result).fittings().size()!=4)
                    throw new AssertionError("The retrieved gun must contain the chosen fittings and leave the bench clear");
                client.gameMode.handleContainerInput(menu.containerId,WorkshopMenu.HOTBAR_START,0,ContainerInput.PICKUP,player);
                player.closeContainer();
                IndustryClientChecks.language(client, previousLanguage);
                stage=Stage.RETURN;
            }
            case RETURN -> {
                if (!(player.getMainHandItem().is(Armory.gun(WeaponBody.TYPE_100)))) return;
                var reload = KeyMapping.get(Armory.RELOAD_KEY);
                if (reload == null || reload.getDefaultKey().getValue() != InputConstants.KEY_R)
                    throw new AssertionError("Default reload binding");
                var melee = KeyMapping.get(Armory.MELEE_KEY);
                if (melee == null || melee.getDefaultKey().getValue() != InputConstants.KEY_V)
                    throw new AssertionError("Default buttstock strike binding");
                KeyMapping.click(reload.getKey());
                stage=Stage.LOAD;
            }
            case LOAD -> {
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=4) return;
                if (Math.abs(NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1)).getNewFovModifier()-1)>.001F)
                    throw new AssertionError("Unraised gun zoomed");
                AimOverlayChecks.begin(client, 3);
                client.gui.hud.getChat().clearMessages(false);
                player.setXRot(3);
                client.options.keyUse.setDown(true);
                KeyMapping.click(client.options.keyUse.getKey());
                frames=0;
                stage=Stage.AIM;
            }
            case AIM -> {
                if (!player.isUsingItem() || ++frames<12) return;
                AimOverlayChecks.crosshair(true);
                var fov = NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1));
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=4 || Math.abs(fov.getNewFovModifier()-.25F)>.001F)
                    throw new AssertionError("Right click must aim at 4× and retain rounds");
                stage=Stage.SAVING;
                picture(client,"armory-scope.png",() -> {
                    var server = client.getSingleplayerServer();
                    var id = player.getUUID();
                    server.execute(() -> server.getPlayerList().getPlayer(id).getInventory().add(Armory.PISTOL_AMMO.toStack(2)));
                    client.options.keyAttack.setDown(true);
                    frames=0;
                    stage=Stage.HOLD;
                });
            }
            case HOLD -> {
                if (player.getMainHandItem().getDamageValue() >= 3 && ++frames == 2) firePicture(client, "scoped");
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=0 || player.getMainHandItem().getDamageValue()!=6) return;
                client.options.keyAttack.setDown(false);
                client.options.keyUse.setDown(false);
                player.setXRot(0);
                if (player.getInventory().countItem(Armory.PISTOL_AMMO.get())!=0) throw new AssertionError("Unsynced reserves");
                frames=0;
                stage=Stage.HAND_PICTURE;
            }
            case HAND_PICTURE -> {
                if (++frames<8) return;
                AimOverlayChecks.crosshair(false);
                AimOverlayChecks.restore(client);
                stage=Stage.SAVING;
                picture(client,"armory-first-person.png",() -> {
                    KeyMapping.click(client.options.keyInventory.getKey());
                    frames=0;
                    stage=Stage.INVENTORY_PICTURE;
                });
            }
            case INVENTORY_PICTURE -> {
                if (!(client.gui.screen() instanceof InventoryScreen) || ++frames<6) return;
                var chest = player.getInventory().getItem(PLATE_SAMPLE);
                var tooltip = chest.getTooltipLines(Item.TooltipContext.of(client.level), player, TooltipFlag.NORMAL);
                String count = Component.translatable("armory.beatjapgun.plates", 1, 3).getString();
                if (tooltip.stream().noneMatch(line -> line.getString().equals(count))) throw new AssertionError("Missing plate count");
                stage=Stage.SAVING;
                picture(client,"armory-inventory.png",() -> {
                    player.closeContainer();
                    var server = client.getSingleplayerServer();
                    var id = player.getUUID();
                    server.execute(() -> {
                        var gun = new ItemStack(Armory.gun(WeaponBody.C96));
                        GunLoadout.EMPTY.setRounds(gun, 2);
                        server.getPlayerList().getPlayer(id).setItemInHand(InteractionHand.MAIN_HAND, gun);
                    });
                    frames=0;
                    stage = Stage.IRON_SIGHTS;
                });
            }
            case IRON_SIGHTS -> {
                if (client.gui.screen()!=null || !player.getMainHandItem().is(Armory.gun(WeaponBody.C96))) return;
                if (frames == 0) AimOverlayChecks.iron(client);
                if (++frames<8) return;
                client.options.keyUse.setDown(true);
                KeyMapping.click(client.options.keyUse.getKey());
                frames=0;
                stage=Stage.IRON_VIEW;
            }
            case IRON_VIEW -> {
                if (!player.isUsingItem() || client.getWindow().getWidth()!=656 || ++frames<12) return;
                AimOverlayChecks.crosshair(true);
                stage=Stage.SAVING;
                picture(client, "armory-iron.png", () -> {
                    AimOverlayChecks.restore(client);
                    frames=0;
                    stage=Stage.PISTOL;
                });
            }
            case PISTOL -> {
                if (!player.isUsingItem()) return;
                if (frames++==0) {
                    var fov = NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1));
                    if (Math.abs(fov.getNewFovModifier()-1/1.2F)>.001F || GunLoadout.of(player.getMainHandItem()).rounds()!=2)
                        throw new AssertionError("Iron sights aim at 1.2× without firing");
                    client.options.keyAttack.setDown(true);
                    KeyMapping.click(client.options.keyAttack.getKey());
                }
                if (frames == 4) firePicture(client, "handheld");
                if (frames<20 || GunLoadout.of(player.getMainHandItem()).rounds()==2) return;
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=1)
                    throw new AssertionError("A held pistol attack should fire only once");
                client.options.keyAttack.setDown(false);
                client.options.keyUse.setDown(false);
                var server = client.getSingleplayerServer();
                var id = player.getUUID();
                server.execute(() -> server.getPlayerList().getPlayer(id).setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD)));
                stage=Stage.SHIELD;
            }
            case SHIELD -> {
                if (player.isUsingItem() || !player.getOffhandItem().is(Items.SHIELD)) return;
                client.options.keyUse.setDown(true);
                KeyMapping.click(client.options.keyUse.getKey());
                stage=Stage.SHIELD_FIRE;
            }
            case SHIELD_FIRE -> {
                if (!player.isBlocking()) return;
                var fov = NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1));
                if (Math.abs(fov.getNewFovModifier()-1)>.001F || player.getUsedItemHand()!=InteractionHand.OFF_HAND)
                    throw new AssertionError("Right click must raise the off-hand shield without aiming");
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=0) {
                    KeyMapping.click(client.options.keyAttack.getKey());
                    return;
                }
                client.options.keyUse.setDown(false);
                pass("blank-driven workshop, vector fittings at two GUI scales, baked models, "
                        + "reload and melee bindings, scope and iron sights, automatic reload, semi-automatic fire, "
                        + "and one-handed shield fire.");
                OfficerSwordClientChecks.arrange(client);
                frames = 0;
                stage = Stage.SWORDS;
            }
            case SWORDS -> {
                if (!OfficerSwordClientChecks.ready(client) || ++frames < 15) return;
                stage=Stage.SAVING;
                picture(client, OfficerSwordClientChecks.pictureName(), () -> {
                    frames = 0;
                    if (OfficerSwordClientChecks.advance(client)) stage = Stage.SWORDS;
                    else client.stop();
                });
            }
            default -> {}
        }
    }

    static boolean checkingCrewPoses() { return stage == Stage.CREW_POSES; }

    static void crewPosesPassed(Minecraft client) {
        pass("crew poses, empty assistant, synced suppression, crate offer, solo pickup and recall.");
        openFuel(client);
    }

    private static void openFuel(Minecraft client) {
        stage = Stage.GENERATOR_FUEL;
        GeneratorClientChecks.openFuel(client);
    }

    private static void pass(String result) {
        try {
            Files.writeString(report, "PASS: " + result + "\n", StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void click(AbstractContainerScreen<?> screen, int x, int y) {
        var event = new MouseButtonEvent(screen.getLeftPos() + x, screen.getTopPos() + y,
                new MouseButtonInfo(InputConstants.MOUSE_BUTTON_LEFT, 0));
        if (!screen.mouseClicked(event, false))
            throw new AssertionError(screen.getClass().getSimpleName() + " did not accept the click at " + x + ", " + y);
        screen.mouseReleased(event);
    }

    private static Button find(AbstractContainerScreen<?> screen, Component label) {
        for (var child:screen.children()) if (child instanceof Button b && b.visible &&
                b.getMessage().getString().strip().equals(label.getString())) return b;
        return null;
    }
    private static void move(Minecraft client,int from,int to) {
        var player = client.player;
        int id = player.containerMenu.containerId;
        client.gameMode.handleContainerInput(id,from,0,ContainerInput.PICKUP,player);
        client.gameMode.handleContainerInput(id,to,0,ContainerInput.PICKUP,player);
    }
    private static void press(WorkshopScreen screen,Component label) {
        var button=find(screen,label);
        if (button==null || !button.active) throw new AssertionError("Disabled or absent button "+label);
        button.onPress(new KeyEvent(InputConstants.KEY_SPACE,0,0));
    }
    private static void verifyModels(Minecraft client) {
        var enchants = client.level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var rifle = new ItemStack(Armory.gun(WeaponBody.ZHONGZHENG_RIFLE));
        rifle.enchant(enchants.getOrThrow(GunEnchantment.EXTENDED_FEED.key), 2);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.QUICK_HANDS.key), 3);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.LONG_SHOT.key), 2);
        var tooltip = rifle.getTooltipLines(Item.TooltipContext.of(client.level), client.player, TooltipFlag.NORMAL)
                .stream().map(Component::getString).toList();
        boolean skilled = ModList.get().isLoaded("beatjap");
        if (!tooltip.contains(Component.translatable("armory.beatjapgun.ammo_count", 0, 8).getString())
                || !tooltip.contains(Component.translatable("armory.beatjapgun.reload_ticks", skilled ? 8 : 20).getString())
                || !tooltip.contains(Component.translatable("armory.beatjapgun.stats", "18", 16, "62.4").getString())
                || !tooltip.contains(Component.translatable("armory.beatjapgun.distance_stats", "30", "20.88").getString()))
            throw new AssertionError("Enchanted rifle tooltip " + tooltip);
        pass("enchanted rifle capacity, reload, range and conditional damage.");
        if (skilled) {
            if (!tooltip.contains(Component.translatable("armory.beatjapgun.skill_damage", 80).getString())
                    || !tooltip.contains(Component.translatable("armory.beatjapgun.skill_steadiness", 80, 60).getString()))
                throw new AssertionError("Missing synchronized personal bonuses " + tooltip);
            pass("personal damage, recoil, spread and reload use the local player's synced skills.");
        }
        for (var body:WeaponBody.values()) {
            var id=Armory.id(body.id());
            var gun = new ItemStack(Armory.gun(body));
            var lines = gun.getTooltipLines(Item.TooltipContext.of(client.level),client.player,TooltipFlag.NORMAL)
                    .stream().map(Component::getString).toList();
            if (!lines.contains(Component.translatable("faction.beatjapgun."+body.faction).getString()) ||
                    // Skip the item name: some model names carry their year (Thompson M1928).
                    lines.stream().skip(1).anyMatch(line -> line.contains(Integer.toString(body.year))))
                throw new AssertionError("Tooltip faction or unwanted date on " + body);
            var drawing = Armory.id("workshop/"+body.id()+".svg");
            if (client.getResourceManager().getResource(drawing).isEmpty()) throw new AssertionError("Missing vector " + drawing);
            verifyMaterialModel(client, gun, id);
        }
        for (var part : PARTS)
            verifyMaterialModel(client, new ItemStack(Armory.module(part)), Armory.id(part.getSerializedName()));
        for (var sample : OfficerSwordClientChecks.samples()) {
            for (String name : List.of("type98_officer_sword_sheathed", "type98_officer_sword")) {
                var id = sample.get(DataComponents.ITEM_MODEL);
                if (!Armory.id(name).equals(id)) throw new AssertionError("Unexpected officer sword model " + id);
                verifyModel(client, sample, id, Armory.id("item/" + name), Armory.id("item/officer_sword_materials"));
                OfficerSword.toggle(sample);
            }
        }
        pass("officer sword display contexts, drawn and sheathed.");
    }

    private static void verifyMaterialModel(Minecraft client, ItemStack stack, Identifier id) {
        var material = Armory.id("item/armory_materials");
        verifyModel(client, stack, id, material, material);
    }

    private static void verifyModel(Minecraft client, ItemStack stack, Identifier id, Identifier icon, Identifier held) {
        if (client.getModelManager().getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Missing "+id);
        var contexts = EnumSet.of(ItemDisplayContext.GUI,ItemDisplayContext.FIRST_PERSON_RIGHT_HAND,ItemDisplayContext.THIRD_PERSON_RIGHT_HAND);
        if (stack.is(MeleeItems.OFFICER_SWORD.get())) contexts.add(ItemDisplayContext.FIXED);
        for (var context:contexts) {
            var state=new TrackingItemStackRenderState();
            client.getItemModelResolver().updateForLiving(state,stack,context,client.player);
            var material=state.pickParticleMaterial(RandomSource.create(0));
            var base = context == ItemDisplayContext.GUI ? icon : held;
            if (state.getModelBoundingBox().getSize()<=0 || material==null ||
                    !material.sprite().contents().name().equals(base))
                throw new AssertionError("Missing weapon geometry or shared material for "+id+" in "+context);
            if (stack.is(MeleeItems.OFFICER_SWORD.get())) OfficerSwordClientChecks.verifyLayers(state, stack, context, base);
        }
    }

    private static void firePicture(Minecraft client, String scene) {
        picture(client, "fire-" + scene + ".png", () -> {});
    }

    static void picture(Minecraft client,String name,Runnable next) {
        var screen = client.gui.screen() instanceof WorkshopScreen w && w.getMenu().body()!=null ? w : null;
        var inventory = client.gui.screen() instanceof InventoryScreen i ? i : null;
        int scale = client.getWindow().getGuiScale();
        int left = screen == null ? 0 : (screen.getLeftPos()+81)*scale;
        int top = screen == null ? 0 : (screen.getTopPos()+47)*scale;
        Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
            try(image) {
                if (screen != null) {
                    verifyDrawing(image, left, top, scale, name);
                    if (name.startsWith("armory-fitting-")) {
                        var menu = screen.getMenu();
                        verifySlot(image, screen, menu.getSlot(WorkshopMenu.slotFor(3)), scale, true);
                        verifySlot(image, screen, menu.getSlot(WorkshopMenu.INVENTORY_START+partPreview), scale, false);
                    }
                }
                if (inventory != null) {
                    for (int i=0; i<PARTS.size(); i++) {
                        var sample = inventory.getMenu().getSlot(9+i);
                        if (!sample.getItem().is(Armory.module(PARTS.get(i)))) throw new AssertionError("Missing inventory sample "+PARTS.get(i));
                        verifySlot(image, inventory, sample, scale, false);
                    }
                    var slot = inventory.getMenu().getSlot(PLATE_SAMPLE);
                    int x = inventory.getLeftPos() + slot.x + 2, y = inventory.getTopPos() + slot.y + 15;
                    for (int i = 0; i < 13; i++)
                        if (((image.getPixel((x + i) * scale, y * scale) & 0xffffff) == 0x985e3a) != (i < 7))
                            throw new AssertionError("Expected half a plate bar below the durability bar");
                }
                image.writeToFile(report.resolveSibling(name));
            }
            catch(Exception e) { throw new IllegalStateException(e); }
            client.execute(next);
        });
    }

    private static int ink(int rgb) {
        return switch (rgb & 0xffffff) {
            case 0x72d0d3 -> 1;
            case 0xe7f5f2 -> 2;
            case 0xe37275 -> 3;
            case 0xebcb81 -> 4;
            case 0x83cb93 -> 5;
            case 0xfc4f52, 0x65e85e, 0xffdd55 -> throw new AssertionError("Legacy fluorescent fitting ink");
            default -> 0;
        };
    }

    private static void verifySlot(NativeImage image, AbstractContainerScreen<?> screen, Slot slot, int scale, boolean blueprint) {
        int lines=0, material=0;
        for (int y=0; y<16; y++) for (int x=0; x<16; x++) {
            int color=image.getPixel((screen.getLeftPos()+slot.x+x)*scale, (screen.getTopPos()+slot.y+y)*scale);
            if (ink(color)>0) lines++;
            else if (Math.abs((color>>16 & 255)-(color & 255))>4) material++;
        }
        if (blueprint ? lines<12 : lines!=0 || material<12)
            throw new AssertionError("Wrong appearance in "+(blueprint ? "fitting well" : "player inventory")+" for "+slot.getItem());
    }

    private static void verifyDrawing(NativeImage pixels, int left, int top, int scale, String name) {
        int[] counts = new int[6];
        byte[] drawing = new byte[192*58];
        for (int y = 0; y < 58; y++) {
            for (int x = 0; x < 192; x++) {
                int sx = left+x*scale, sy = top+y*scale;
                int color = pixels.getPixel(sx,sy);
                int ink = ink(color);
                if (ink == 0) continue;
                drawing[y*192+x] = (byte)ink;
                counts[ink]++;
                for (int dy=0; dy<scale; dy++) for (int dx=0; dx<scale; dx++) {
                    if (pixels.getPixel(sx+dx,sy+dy) != color)
                        throw new AssertionError("Partial Minecraft GUI pixel in " + name);
                }
            }
        }
        int highlights = counts[3]+counts[4]+counts[5];
        if (counts[1]<100 || counts[2]<100 || counts[3]<4 || counts[4]<4 || counts[5]<4 ||
                highlights*3>counts[1]+counts[2] || counts[1]+counts[2]+highlights>drawing.length/8)
            throw new AssertionError("Expected an open outline with all five inks in " + name);
        if (name.equals("armory-workshop-type_100.png")) barePixels = drawing;
        if (name.startsWith("armory-fitting-")) {
            var part = PARTS.get(partPreview);
            int outlines = 0, accents = 0;
            for (int i=0; i<drawing.length; i++) {
                if (drawing[i]==barePixels[i] || drawing[i]==0) continue;
                if (drawing[i]<=2) outlines++;
                else accents++;
            }
            if (outlines<10 || accents<1 || accents*2>outlines)
                throw new AssertionError("Expected visible cyan/white linework with restrained accents for "+part
                        +": "+outlines+" outline pixels, "+accents+" accents");
            for (var seen : singlePixels.values()) if (Arrays.equals(seen,drawing))
                throw new AssertionError("Two fittings have the same visible decal");
            singlePixels.put(part, drawing);
        }
        if (name.equals("armory-workshop.png")) {
            var expected = barePixels.clone();
            for (var p : List.of(WorkshopModule.BUDDY_PORTRAIT, WorkshopModule.SCOPE, WorkshopModule.QUICK_RELEASE, WorkshopModule.EXTENDED_MAGAZINE)) {
                var single = singlePixels.get(p);
                for (int i=0;i<expected.length;i++) if (single[i]!=barePixels[i]) expected[i]=single[i];
            }
            if (!Arrays.equals(expected,drawing)) throw new AssertionError("Installed decals must follow their parts across slots");
            fittedPixels = drawing;
        }
        if (name.equals("armory-workshop-rescaled.png") && !Arrays.equals(fittedPixels,drawing))
            throw new AssertionError("Changing GUI scale changed the gun's logical pixels");
    }
}
