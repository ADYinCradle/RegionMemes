package dev.regionmemes.checks;

import com.mojang.blaze3d.platform.InputConstants;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.CookingRecipe.Technique;
import dev.regionalmemes.cooking.Kitchen;
import dev.regionalmemes.cooking.client.CookingScreen;
import java.nio.file.Path;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LayeredCauldronBlock;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.BlockHitResult;

final class KitchenClientCheck {
    private static boolean started;
    private static boolean done;
    private enum Step { MIX, PICK_UP, SWITCH, PLACE_SAUCE, PLATE, COLLECT, EXTEND, RACK_TAB, DRY, BARREL_TAB, FERMENT, WOK_TAB, FRY, FRIED, ADD_STATIONS, BASKET_TAB, WASH, PRESS_TAB, PRESS, POT_TAB, BOIL, COOKED, DISCONNECT, CLOSED }
    private static Step step = Step.MIX;
    private static boolean bowlCaptured;
    private static int dishFrames;
    private static int friedFrames;
    private static int cookedFrames;

    // Run before the rendering checks so the other stages can use their own screens and screenshots.
    static boolean running(Minecraft client) {
        if (done) return false;
        if (!started) {
            if (client.gui.screen() != null || client.getSingleplayerServer() == null) return true;
            started = true;
            openKitchen(client);
        } else if (client.gui.screen() instanceof CookingScreen screen) {
            checkKitchen(client, screen);
        } else if (step == Step.CLOSED && client.gui.screen() == null
                && client.player.containerMenu == client.player.inventoryMenu) {
            done = true;
            System.out.println("PASS: mixed sauce, plated San Zhi, dried, fermented, fried a cicada, washed ingredients, "
                    + "pressed oil, boiled a filled dumpling and disconnected the remote board.");
        }
        return !done;
    }

    private static void openKitchen(Minecraft client) {
        var server = client.getSingleplayerServer();
        var id = client.player.getUUID();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            var pos = player.blockPosition().east();
            for (int i = 0; i <= 9; i++) level.setBlockAndUpdate(pos.east(i).below(), Kitchen.COUNTER.get().defaultBlockState());
            level.setBlockAndUpdate(pos, Kitchen.BOWL.get().defaultBlockState());
            level.setBlockAndUpdate(pos.east(9), Kitchen.BOARD.get().defaultBlockState());
            level.getBlockState(pos).useWithoutItem(level, player, new BlockHitResult(Vec3.atCenterOf(pos), Direction.UP, pos, false));
            var menu = (CookingMenu) player.containerMenu;
            menu.getSlot(0).set(new ItemStack(Items.HONEY_BOTTLE, 2));
            menu.getSlot(1).set(new ItemStack(Items.GLOW_BERRIES));
            menu.getSlot(CookingMenu.UTENSIL_SLOTS).set(new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("regional_memes:washed_rat")), 2));
        });
    }

    private static void checkKitchen(Minecraft client, CookingScreen screen) {
        var menu = screen.getMenu();
        var out = menu.getSlot(CookingMenu.RESULT_SLOT).getItem();
        var mode = client.gameMode;
        var player = client.player;
        var server = client.getSingleplayerServer();
        var anchor = menu.tabs().getFirst().pos();
        switch (step) {
            case MIX -> {
                if (menu.canStart() && click(screen, Component.translatable("gui.regional_memes.cooking.mix"))) step = Step.PICK_UP;
            }
            case PICK_UP -> {
                if (!bowlCaptured && menu.working() && menu.progress(21) >= 5) {
                    bowlCaptured = true;
                    screenshot(client, "kitchen-seasoning-bowl.png");
                }
                if (out.is(RegionalMemes.DIPPING_SAUCE.get())) {
                    mode.handleContainerInput(menu.containerId, CookingMenu.RESULT_SLOT, 0, ContainerInput.PICKUP, player);
                    step = Step.SWITCH;
                }
            }
            case SWITCH -> {
                if (!menu.getCarried().is(RegionalMemes.DIPPING_SAUCE.get())) return;
                if (menu.tabs().size() != 2) throw new AssertionError("Connected tabs " + menu.tabs());
                var tab = menu.tabs().get(1);
                var p = tab.pos();
                var name = Component.translatable("gui.regional_memes.cooking.tab", tab.block().getName(), p.getX(), p.getY(), p.getZ());
                if (click(screen, name)) step = Step.PLACE_SAUCE;
            }
            case PLACE_SAUCE -> {
                if (menu.currentTab().method() != Technique.PLATE || menu.getCarried().isEmpty()) return;
                if (!menu.getCarried().has(DataComponents.POTION_CONTENTS)) throw new AssertionError("Flavor lost at tab switch");
                mode.handleContainerInput(menu.containerId, 1, 0, ContainerInput.PICKUP, player);
                mode.handleContainerInput(menu.containerId, CookingMenu.UTENSIL_SLOTS, 0, ContainerInput.QUICK_MOVE, player);
                step = Step.PLATE;
            }
            case PLATE -> {
                if (menu.canStart() && click(screen, Component.translatable("gui.regional_memes.cooking.plate"))) step = Step.COLLECT;
            }
            case COLLECT -> {
                if (!out.is(RegionalMemes.SAN_ZHI.get()) || ++dishFrames < 4) return;
                if (!out.has(DataComponents.POTION_CONTENTS) || !bowlCaptured) throw new AssertionError("Missing flavor or bowl progress");
                screenshot(client, "kitchen-cutting-board.png");
                step = Step.EXTEND;
            }
            case EXTEND -> {
                var uuid = player.getUUID();
                server.execute(() -> {
                    var cook = server.getPlayerList().getPlayer(uuid);
                    var level = server.overworld();
                    var rack = anchor.south();
                    var barrel = rack.east();
                    var wok = rack.south();
                    level.setBlockAndUpdate(rack, RegionalMemes.DRYING_RACK.get().defaultBlockState());
                    level.setBlockAndUpdate(barrel, RegionalMemes.BREWING_BARREL.get().defaultBlockState());
                    level.setBlockAndUpdate(wok.below(), Blocks.CAMPFIRE.defaultBlockState());
                    level.setBlockAndUpdate(wok, Kitchen.WOK.get().defaultBlockState());
                    for (var pos : List.of(rack, barrel, wok)) {
                        var station = (CookingMenu) level.getBlockState(pos).getMenuProvider(level, pos).createMenu(0, cook.getInventory(), cook);
                        if (pos.equals(rack)) station.getSlot(0).set(new ItemStack(Items.COD));
                        if (pos.equals(barrel)) {
                            station.getSlot(0).set(new ItemStack(ReleaseChecks.item("mature_bean_brick")));
                            station.getSlot(1).set(new ItemStack(ReleaseChecks.item("brine_bucket")));
                        }
                        if (pos.equals(wok)) {
                            station.getSlot(0).set(new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("regional_memes:washed_cicada"))));
                            station.getSlot(1).set(RegionalMemes.SEED_OIL.toStack());
                        }
                    }
                });
                step = Step.RACK_TAB;
            }
            case RACK_TAB -> {
                if (menu.tabs().size() == 5 && selectStation(screen, Technique.DRY)) step = Step.DRY;
            }
            case DRY -> {
                if (menu.currentTab().method() == Technique.DRY && menu.canStart() && clickAction(screen, "dry")) step = Step.BARREL_TAB;
            }
            case BARREL_TAB -> {
                if (menu.working() && selectStation(screen, Technique.FERMENT)) step = Step.FERMENT;
            }
            case FERMENT -> {
                if (menu.currentTab().method() == Technique.FERMENT && menu.canStart() && clickAction(screen, "ferment")) step = Step.WOK_TAB;
            }
            case WOK_TAB -> {
                if (menu.working() && selectStation(screen, Technique.FRY)) step = Step.FRY;
            }
            case FRY -> {
                if (menu.currentTab().method() == Technique.FRY && menu.canStart() && clickAction(screen, "fry")) step = Step.FRIED;
            }
            case FRIED -> {
                if (!out.is(RegionalMemes.FRIED_CICADA.get()) || !menu.getSlot(3).getItem().is(Items.GLASS_BOTTLE)) return;
                if (++friedFrames < 4) return;
                screenshot(client, "regional-kitchen-wok.png");
                step = Step.ADD_STATIONS;
            }
            case ADD_STATIONS -> {
                var uuid = player.getUUID();
                server.execute(() -> {
                    var cook = server.getPlayerList().getPlayer(uuid);
                    var world = server.overworld();
                    var press = anchor.west();
                    var basket = press.west();
                    var pot = anchor.north();
                    world.setBlockAndUpdate(press, Kitchen.PRESS.get().defaultBlockState());
                    world.setBlockAndUpdate(basket, Kitchen.BASKET.get().defaultBlockState());
                    world.setBlockAndUpdate(basket.north(), Blocks.WATER_CAULDRON.defaultBlockState().setValue(LayeredCauldronBlock.LEVEL, 3));
                    world.setBlockAndUpdate(pot.below(), Blocks.CAMPFIRE.defaultBlockState());
                    world.setBlockAndUpdate(pot, Kitchen.POT.get().defaultBlockState());
                    for (var p : List.of(press, basket, pot)) {
                        var station = (CookingMenu) world.getBlockState(p).getMenuProvider(world, p).createMenu(0, cook.getInventory(), cook);
                        if (p.equals(basket)) station.getSlot(0).set(new ItemStack(ReleaseChecks.item("rat"), 3));
                        else if (p.equals(press)) {
                            station.getSlot(0).set(new ItemStack(Items.PUMPKIN_SEEDS, 4));
                            station.getSlot(1).set(new ItemStack(Items.GLASS_BOTTLE));
                        } else {
                            var raw = new ItemStack(ReleaseChecks.item("raw_dumpling"));
                            raw.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(new ItemStack(Items.GOLDEN_CARROT))));
                            station.getSlot(0).set(raw);
                            station.getSlot(1).set(new ItemStack(Items.WATER_BUCKET));
                        }
                    }
                });
                step = Step.BASKET_TAB;
            }
            case BASKET_TAB -> {
                if (menu.tabs().size() == 8 && selectStation(screen, Technique.WASH)) step = Step.WASH;
            }
            case WASH -> {
                if (menu.currentTab().method() == Technique.WASH && menu.canStart() && clickAction(screen,"wash")) step = Step.PRESS_TAB;
            }
            case PRESS_TAB -> {
                if (out.is(ReleaseChecks.item("washed_rat")) && out.getCount() == 3 && selectStation(screen, Technique.PRESS)) step = Step.PRESS;
            }
            case PRESS -> {
                if (menu.currentTab().method() == Technique.PRESS && menu.canStart() && clickAction(screen,"press")) step = Step.POT_TAB;
            }
            case POT_TAB -> {
                if (out.is(RegionalMemes.SEED_OIL.get()) && selectStation(screen, Technique.BOIL)) step = Step.BOIL;
            }
            case BOIL -> {
                if (menu.currentTab().method() == Technique.BOIL && menu.canStart() && clickAction(screen,"boil")) step = Step.COOKED;
            }
            case COOKED -> {
                if (!out.is(RegionalMemes.TABLE_DUMPLING_ITEM.get()) || ++cookedFrames < 4) return;
                if (!out.get(DataComponents.CONTAINER).copyOne().is(Items.GOLDEN_CARROT) || !menu.getSlot(3).getItem().is(Items.BUCKET))
                    throw new AssertionError("Pot lost filling or bucket");
                if (cookedFrames == 4) screenshot(client,"farm-kitchen-stockpot.png");
                if (selectStation(screen, Technique.PLATE)) step = Step.DISCONNECT;
            }
            case DISCONNECT -> {
                if (menu.tabs().size() != 8 || menu.currentTab().method() != Technique.PLATE) return;
                if (!out.is(RegionalMemes.SAN_ZHI.get())) {
                    throw new AssertionError("Changing kitchen layout lost the current utensil");
                }
                server.execute(() -> server.overworld().setBlockAndUpdate(anchor.east(4).below(), Blocks.AIR.defaultBlockState()));
                step = Step.CLOSED;
            }
            case CLOSED -> { }
        }
    }

    private static boolean selectStation(CookingScreen screen, Technique method) {
        for (var tab : screen.getMenu().tabs()) {
            if (tab.method() == method) {
                var p = tab.pos();
                if (click(screen, Component.translatable("gui.regional_memes.cooking.tab", tab.block().getName(), p.getX(), p.getY(), p.getZ()))) return true;
                click(screen, Component.literal(screen.getMenu().tabs().indexOf(tab) >= 6 ? "›" : "‹"));
                return false;
            }
        }
        return false;
    }

    private static boolean clickAction(CookingScreen screen, String action) {
        return click(screen, Component.translatable("gui.regional_memes.cooking." + action));
    }

    private static boolean click(CookingScreen screen, Component name) {
        for (var child : screen.children()) {
            if (child instanceof Button button && button.active && button.getMessage().getString().equals(name.getString())) {
                var event = new MouseButtonEvent(button.getX() + button.getWidth() / 2, button.getY() + button.getHeight() / 2,
                        new MouseButtonInfo(InputConstants.MOUSE_BUTTON_LEFT, 0));
                screen.mouseClicked(event, false);
                screen.mouseReleased(event);
                return true;
            }
        }
        return false;
    }

    private static void screenshot(Minecraft client, String name) {
        var path = Path.of(System.getProperty("regionmemes.checkReport")).resolveSibling(name);
        Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
            try (image) {
                image.writeToFile(path);
            } catch (Exception e) {
                throw new IllegalStateException(e);
            }
        });
    }

}
