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
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CrossCollisionBlock;
import net.minecraft.world.level.block.LayeredCauldronBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class KitchenClientCheck {
    private static boolean started;
    private static boolean done;
    private enum Step { MIX, PICK_UP, SWITCH, PLACE_SAUCE, PLATE, COLLECT, EXTEND, RACK_TAB, DRY, BARREL_TAB,
        FERMENT, WOK_TAB, FRY, FRIED, ADD_STATIONS, BASKET_TAB, WASH, PRESS_TAB, PRESS, POT_TAB, BOIL, COOKED,
        DISCONNECT, CLOSED, COUNTER_VIEW, COUNTER_BOIL, COUNTER_BOWL, COUNTER_MIX, SERVE, SERVED, FINISH }
    private static Step step = Step.MIX;
    private static boolean bowlCaptured;
    private static int dishFrames;
    private static int friedFrames;
    private static int cookedFrames;
    private static BlockPos counter;
    private static int viewFrames, readyFrames;
    private static float previousYaw, previousPitch;
    private static boolean hidHud;

    static int counterParts(BlockState state) {
        int count = 1;
        var sides = CrossCollisionBlock.PROPERTY_BY_DIRECTION;
        for (var side : Direction.Plane.HORIZONTAL) {
            // One bridge per connected edge, one leg per exposed corner.
            if (state.getValue(sides.get(side))) count++;
            else if (!state.getValue(sides.get(side.getCounterClockWise()))) count++;
        }
        return count;
    }

    // Run before the rendering checks so the other stages can use their own screens and screenshots.
    static boolean running(Minecraft client) {
        if (done) return false;
        if (!started) {
            if (client.gui.screen() != null || client.getSingleplayerServer() == null) return true;
            started = true;
            openKitchen(client);
        } else if (client.gui.screen() instanceof CookingScreen screen) {
            checkKitchen(client, screen);
        } else if (client.gui.screen() == null && client.player.containerMenu == client.player.inventoryMenu) {
            if (step == Step.CLOSED) buildCounter(client);
            else if (step == Step.COUNTER_VIEW) inspectCounter(client);
            else if (step == Step.FINISH) {
                done = true;
                System.out.println("PASS: mixed sauce, plated San Zhi, dried, fermented, fried a cicada, washed ingredients, "
                        + "pressed oil, boiled a filled dumpling, disconnected the remote board, opened joined counters "
                        + "and collected two freshly cooked outputs and their containers.");
            }
        }
        return !done;
    }

    private static void fillPot(CookingMenu station) {
        var raw = new ItemStack(ReleaseChecks.item("raw_dumpling"));
        raw.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(new ItemStack(Items.GOLDEN_CARROT))));
        station.getSlot(0).set(raw);
        station.getSlot(1).set(new ItemStack(Items.WATER_BUCKET));
    }

    // Separate from the previous network so only this counter's dishes can be collected.
    private static void buildCounter(Minecraft client) {
        var server = client.getSingleplayerServer();
        var uuid = client.player.getUUID();
        server.execute(() -> {
            var cook = server.getPlayerList().getPlayer(uuid);
            var level = cook.level();
            // Keep the previous test's campfire smoke out of the scene, and look down onto the work surface.
            var view = counter.south(4).west(2);
            level.setBlockAndUpdate(view, Blocks.SMOOTH_STONE.defaultBlockState());
            cook.teleportTo(view.getX() + 0.5, view.getY() + 1.0, view.getZ() + 0.5);
            var cabinets = List.of(counter.west(2), counter.west(), counter, counter.east(), counter.east(2), counter.east(2).south());
            var tools = List.of(Kitchen.PRESS.get(), Kitchen.BOWL.get(), Kitchen.POT.get(), Kitchen.WOK.get(),
                    RegionalMemes.BREWING_BARREL.get(), Kitchen.BOARD.get());
            level.setBlockAndUpdate(counter.below(), Blocks.CAMPFIRE.defaultBlockState());
            for (int i = 0; i < cabinets.size(); i++) {
                var p = cabinets.get(i);
                level.setBlockAndUpdate(p, Block.updateFromNeighbourShapes(Kitchen.COUNTER.get().defaultBlockState(), level, p));
                level.setBlockAndUpdate(p.above(), tools.get(i).defaultBlockState());
            }
            for (var pos : List.of(counter.above(), counter.west().above())) {
                var station = (CookingMenu) level.getBlockState(pos).getMenuProvider(level, pos).createMenu(0, cook.getInventory(), cook);
                if (pos.equals(counter.above())) fillPot(station);
                else {
                    station.getSlot(0).set(new ItemStack(Items.HONEY_BOTTLE));
                    station.getSlot(1).set(new ItemStack(Items.GLOW_BERRIES));
                }
            }
        });
        previousYaw = client.player.getYRot();
        previousPitch = client.player.getXRot();
        hidHud = !client.gui.hud.isHidden();
        if (hidHud) client.gui.hud.toggle();
        step = Step.COUNTER_VIEW;
    }

    private static void inspectCounter(Minecraft client) {
        var player = client.player;
        var center = Vec3.atCenterOf(counter);
        var delta = center.add(0, 0.4, 0).subtract(player.getEyePosition());
        player.setYRot((float) Math.toDegrees(Math.atan2(-delta.x, delta.z)));
        player.setXRot((float) Math.toDegrees(Math.atan2(-delta.y, delta.horizontalDistance())));
        var corner = counter.east(2);
        if (!client.level.getBlockState(corner.south().above()).is(Kitchen.BOARD.get()) || ++viewFrames < 20) return;
        var state = client.level.getBlockState(corner);
        var sides = CrossCollisionBlock.PROPERTY_BY_DIRECTION;
        if (!state.getValue(sides.get(Direction.WEST)) || !state.getValue(sides.get(Direction.SOUTH))
                || state.getValue(sides.get(Direction.NORTH)) || state.getValue(sides.get(Direction.EAST)))
            throw new AssertionError("Incorrect counter corner " + state);
        screenshot(client, "kitchen-joined-counters.png");
        if (hidHud) client.gui.hud.toggle();
        player.setYRot(previousYaw);
        player.setXRot(previousPitch);
        var hit = new BlockHitResult(center.add(0, 0, 0.5), Direction.SOUTH, counter, false);
        client.gameMode.useItemOn(player, InteractionHand.MAIN_HAND, hit);
        step = Step.COUNTER_BOIL;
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
                        } else fillPot(station);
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
                counter = anchor.north(12);
                server.execute(() -> server.overworld().setBlockAndUpdate(anchor.east(4).below(), Blocks.AIR.defaultBlockState()));
                step = Step.CLOSED;
            }
            case COUNTER_BOIL -> {
                if (!menu.assembled() || !menu.canStart()) return;
                if (menu.tabs().size() != 6 || !menu.currentTab().pos().equals(counter.above()) || menu.needsHeat())
                    throw new AssertionError("Counter did not open the heated stockpot " + menu.tabs());
                if (clickAction(screen, "boil")) step = Step.COUNTER_BOWL;
            }
            case COUNTER_BOWL -> {
                if (menu.working() && selectStation(screen, Technique.MIX)) step = Step.COUNTER_MIX;
            }
            case COUNTER_MIX -> {
                if (menu.currentTab().method() == Technique.MIX && menu.canStart() && clickAction(screen, "mix")) step = Step.SERVE;
            }
            case SERVE -> {
                if (menu.readyCount() != 2 || !out.is(RegionalMemes.DIPPING_SAUCE.get()) || ++readyFrames < 4) return;
                if (readyFrames == 4) screenshot(client, "kitchen-counter-collect.png");
                if (click(screen, Component.translatable("gui.regional_memes.cooking.collect", menu.readyCount()))) step = Step.SERVED;
            }
            case SERVED -> {
                var inventory = player.getInventory();
                if (menu.readyCount() != 0 || !out.isEmpty() || menu.getSlot(CookingMenu.RETURN_SLOT).hasItem()) return;
                if (inventory.countItem(RegionalMemes.TABLE_DUMPLING_ITEM.get()) != 1
                        || inventory.countItem(RegionalMemes.DIPPING_SAUCE.get()) != 1
                        || inventory.countItem(Items.GLASS_BOTTLE) != 1 || inventory.countItem(Items.BUCKET) != 1
                        || !inventory.contains(stack -> stack.is(RegionalMemes.TABLE_DUMPLING_ITEM.get())
                                && stack.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyOne().is(Items.GOLDEN_CARROT))
                        || !inventory.contains(stack -> stack.is(RegionalMemes.DIPPING_SAUCE.get()) && stack.has(DataComponents.POTION_CONTENTS)))
                    throw new AssertionError("Counter collection lost, duplicated or changed an output");
                player.closeContainer();
                step = Step.FINISH;
            }
            case CLOSED, COUNTER_VIEW, FINISH -> { }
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
