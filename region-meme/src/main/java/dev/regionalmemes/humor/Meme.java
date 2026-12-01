package dev.regionalmemes.humor;

import com.google.gson.JsonElement;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Consumer;
import java.util.function.Function;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

public final class Meme {
    enum Trigger {
        ENTER_VILLAGE, NEAR, LOOK, INTERACT, TRADE_OPEN, TRADE_COMPLETE, TRADE_RESULT, RESTOCK,
        SPRINT_PAST, DAILY, SNOW, BREAK_BLOCK, VILLAGER_PAIR, VILLAGE_TICK, VILLAGER_TICK, JOB_SITE,
        ENTITY_NEAR_VILLAGE, NATURAL_SPAWN, INSIDE_VILLAGE, PLACE_BLOCK, INTERACT_BLOCK, TRADE_OFFERS, TRADE_SELECT
    }

    enum Scope { VILLAGE, PLAYER, VILLAGER, PAIR, GLOBAL_PLAYER, GLOBAL_VILLAGER }
    enum Target { SPEAKER, OTHER, BOTH }

    record Step(Trigger trigger, List<Identifier> villages, List<Region.Tier> tiers,
                List<Identifier> origins, List<Identifier> otherOrigins, List<Identifier> professions,
                boolean adult, boolean inside, double range, int lookTicks,
                int cooldown, Scope scope, Scope once, int margin, boolean requiresSpeaker,
                Predicate<Context> condition, List<Consumer<Context>> effects,
                List<Identifier> entities) {
        boolean place(Village village) {
            return (villages.isEmpty() || villages.contains(village.region())) && (tiers.isEmpty() || tiers.contains(village.tier()));
        }

        boolean origin(Villager villager, List<Identifier> allowed) {
            return allowed.isEmpty() || villager != null && Humor.regionOf(villager).filter(allowed::contains).isPresent();
        }

        boolean actors(Context context) {
            return speaker(context.speaker) && origin(context.other, otherOrigins);
        }

        boolean speaker(Villager villager) {
            return (!requiresSpeaker || villager != null) && (!adult || villager != null && !villager.isBaby())
                    && origin(villager, origins)
                    && (professions.isEmpty() || hasProfession(villager, professions));
        }

        boolean matchesEntity(Identifier type) { return entities.isEmpty() || entities.contains(type); }

        static Step read(RuleJson json) {
            var trigger = Trigger.valueOf(json.string("trigger").toUpperCase(java.util.Locale.ROOT));
            var once = json.has("once") ? json.choice("once", "", Scope.class) : null;
            int cooldown = json.integer("cooldown", 0, 0, 2400000);
            if ((trigger == Trigger.TRADE_RESULT || trigger == Trigger.RESTOCK || trigger == Trigger.JOB_SITE
                    || trigger == Trigger.TRADE_OFFERS)
                    && (once != null || cooldown != 0)) {
                throw new IllegalArgumentException(trigger + " requires a repeatable policy");
            }
            var effects = json.objects("effects").stream().map(effect -> effect(effect, trigger)).toList();
            if (effects.isEmpty()) throw new IllegalArgumentException("Missing effects");
            var entities = json.ids("entities");
            boolean proximity = trigger == Trigger.ENTITY_NEAR_VILLAGE || trigger == Trigger.NATURAL_SPAWN;
            if (proximity && entities.isEmpty()) throw new IllegalArgumentException(trigger + " requires entities");
            return new Step(trigger, json.ids("regions"), json.list("tiers", element ->
                    Region.Tier.CODEC.parse(com.mojang.serialization.JsonOps.INSTANCE, element).getOrThrow()),
                    json.ids("origins"), json.ids("other_origins"), json.ids("professions"), json.flag("adult"), json.flag("inside"),
                    json.number("range", 8, proximity ? 0 : 1, proximity ? 50 : 48),
                    json.integer("look_ticks", 40, 1, 1200), cooldown,
                    json.choice("scope", "player", Scope.class), once, json.integer("margin", 0, 0, 32),
                    json.has("speaker_required") ? json.flag("speaker_required") : trigger == Trigger.NEAR,
                    json.has("when") ? Meme.condition(json.child("when")) : context -> true, effects, entities);
        }
    }

    public record Context(Identifier rule, ServerLevel level, Village village, ServerPlayer player,
                          Villager speaker, Villager other, BlockPos pos, BlockState block, MerchantOffer offer,
                          HumorTrades.Policy trade, Entity actor) {
        public Context(Identifier rule, ServerLevel level, Village village, ServerPlayer player,
                Villager speaker, Villager other, BlockPos pos, BlockState block, MerchantOffer offer, HumorTrades.Policy trade) {
            this(rule, level, village, player, speaker, other, pos, block, offer, trade, player);
        }

        List<Villager> targets(Target target) {
            var first = java.util.stream.Stream.ofNullable(speaker);
            var second = java.util.stream.Stream.ofNullable(other);
            return switch (target) {
                case SPEAKER -> first.toList();
                case OTHER -> second.toList();
                case BOTH -> java.util.stream.Stream.concat(first, second).distinct().toList();
            };
        }

        String scope(Scope scope) {
            return switch (scope) {
                case VILLAGE -> "village";
                case PLAYER -> actor == null ? null : actor.getStringUUID();
                case GLOBAL_PLAYER -> player == null ? null : player.getStringUUID();
                case VILLAGER, GLOBAL_VILLAGER -> speaker == null ? null : speaker.getStringUUID();
                case PAIR -> speaker == null || other == null ? null : MemeEvents.pairKey(speaker, other);
            };
        }

        boolean chance(double chance) {
            if (trade != null) return trade.chance(this, chance);
            return level.getRandom().nextDouble() < chance;
        }

        public ItemStack completedResult() { return trade == null ? ItemStack.EMPTY : trade.completedResult; }

        public void consumeInteraction() {
            if (trade != null) trade.denied = true;
        }
    }

    private static final Map<Identifier, Consumer<Context>> SPECIALS = new ConcurrentHashMap<>();
    private static final Map<Identifier, Function<RuleJson, Consumer<Context>>> CONFIGURED = new ConcurrentHashMap<>();
    private static final Map<Identifier, Predicate<Context>> SPECIAL_CONDITIONS = new ConcurrentHashMap<>();
    final List<Step> steps;

    private Meme(List<Step> steps) { this.steps = steps; }

    public static void registerSpecial(Identifier id, Consumer<Context> handler) {
        if (SPECIALS.putIfAbsent(Objects.requireNonNull(id), Objects.requireNonNull(handler)) != null) {
            throw new IllegalArgumentException("Special effect already registered: " + id);
        }
    }

    static void registerConfigured(Identifier id, Function<RuleJson, Consumer<Context>> handler) {
        if (CONFIGURED.putIfAbsent(id, handler) != null) throw new IllegalArgumentException("Duplicate effect: " + id);
    }

    static void registerCondition(Identifier id, Predicate<Context> condition) {
        if (SPECIAL_CONDITIONS.putIfAbsent(id, condition) != null) throw new IllegalArgumentException("Duplicate condition: " + id);
    }

    static Meme read(com.google.gson.JsonObject data) {
        var json = new RuleJson(data);
        var steps = json.has("steps") ? json.objects("steps") : List.of(json);
        if (steps.isEmpty()) throw new IllegalArgumentException("Missing steps");
        return new Meme(steps.stream().map(Step::read).toList());
    }

    private static boolean hasProfession(Villager villager, List<Identifier> ids) {
        return villager != null && villager.getVillagerData().profession().unwrapKey()
                .filter(key -> ids.contains(key.identifier())).isPresent();
    }

    private static Predicate<Context> condition(RuleJson json) {
        if (json.has("special")) {
            var id = json.id("special");
            var test = SPECIAL_CONDITIONS.get(id);
            if (test == null) throw new IllegalArgumentException("Unknown special condition " + id);
            return test;
        }
        return switch (json.string("type")) {
            case "survival_player" -> context -> context.player != null && context.player.isAlive()
                    && !context.player.isCreative() && !context.player.isSpectator();
            case "all" -> {
                var checks = json.objects("conditions").stream().map(Meme::condition).toList();
                yield context -> checks.stream().allMatch(check -> check.test(context));
            }
            case "any" -> {
                var checks = json.objects("conditions").stream().map(Meme::condition).toList();
                yield context -> checks.stream().anyMatch(check -> check.test(context));
            }
            case "not" -> condition(json.child("condition")).negate();
            case "chance" -> {
                double chance = json.number("chance", 1, 0, 1);
                yield context -> context.chance(chance);
            }
            case "residence" -> {
                int days = json.integer("days", 1, 0, 3650);
                yield context -> context.player != null
                        && MemeEvents.resides(context.player, context.village, days);
            }
            case "respawn_region" -> {
                var regions = json.ids("regions");
                yield context -> context.player != null && MemeEvents.respawnVillage(context.player)
                        .filter(village -> regions.contains(village.region())).isPresent();
            }
            case "available_villager" -> {
                double fraction = json.number("fraction", 1, 0, 1);
                yield context -> context.speaker != null && context.player != null && !context.speaker.isBaby()
                        && !context.speaker.isSleeping() && !context.speaker.isTrading()
                        && context.village.contains(context.player.blockPosition(), 0)
                        && context.player.containerMenu == context.player.inventoryMenu
                        && context.speaker.hasLineOfSight(context.player)
                        && (context.speaker.getUUID().hashCode() & 0xFFFFFFFFL) / 4294967296.0 < fraction;
            }
            case "armor" -> {
                var armor = List.of(EquipmentSlot.FEET, EquipmentSlot.LEGS, EquipmentSlot.CHEST, EquipmentSlot.HEAD);
                int count = json.integer("pieces", 4, 1, 4);
                var matches = items(json, "items");
                yield context -> context.player != null && armor.stream().filter(slot ->
                        matches.test(context.player.getItemBySlot(slot))).count() >= count;
            }
            case "held_item" -> {
                var matches = items(json, "items");
                String hand = json.string("hand", "either");
                yield switch (hand) {
                    case "main" -> c -> c.player != null && matches.test(c.player.getMainHandItem());
                    case "off" -> c -> c.player != null && matches.test(c.player.getOffhandItem());
                    case "either" -> c -> c.player != null
                            && (matches.test(c.player.getMainHandItem()) || matches.test(c.player.getOffhandItem()));
                    default -> throw new IllegalArgumentException("Invalid hand " + hand);
                };
            }
            case "holding_item" -> context -> context.player != null && !context.player.getMainHandItem().isEmpty();
            case "profession" -> {
                var ids = json.ids(json.has("ids") ? "ids" : "professions");
                yield context -> hasProfession(context.speaker, ids);
            }
            case "day_cycle" -> {
                int period = json.integer("period", 7, 1, 3650);
                int offset = json.integer("offset", 0, 0, period - 1);
                yield context -> Math.floorMod(MemeEvents.day(context.level), period) == offset;
            }
            case "broken_block", "block", "placed_block", "clicked_block" -> {
                var matches = blocks(json, "blocks");
                yield context -> context.block != null && matches.test(context.block);
            }
            case "trade_result" -> {
                var matches = items(json, "items");
                var name = json.has("name") ? net.minecraft.network.chat.Component.translatable(json.string("name")) : null;
                yield context -> context.offer != null && matches.test(context.offer.getResult())
                        && (name == null || name.equals(context.offer.getResult().get(net.minecraft.core.component.DataComponents.ITEM_NAME)));
            }
            case "completed_result" -> {
                var matches = items(json, "items");
                yield context -> matches.test(context.completedResult());
            }
            case "trade_cost" -> {
                var matches = items(json, "items");
                yield context -> context.offer != null && (matches.test(context.offer.getCostA()) || matches.test(context.offer.getCostB()));
            }
            case "health_below" -> {
                double fraction = json.number("fraction", .5, 0, 1);
                yield context -> context.player != null && !context.player.isCreative()
                        && context.player.getHealth() < context.player.getMaxHealth() * fraction;
            }
            case "time" -> {
                int start = json.integer("start", 0, 0, 23999);
                int end = json.integer("end", 23999, 0, 23999);
                yield context -> {
                    long time = Math.floorMod(context.level.getOverworldClockTime(), MemeEvents.DAY);
                    return start <= end ? time >= start && time <= end : time >= start || time <= end;
                };
            }
            case "remembered" -> {
                var key = json.string("key");
                var scope = json.choice("scope", "player", Scope.class);
                yield context -> MemeEvents.remembered(context, key, scope);
            }
            case "active_pair" -> context -> context.other != null;
            default -> throw new IllegalArgumentException("Unknown condition " + json.string("type"));
        };
    }

    private static Consumer<Context> effect(RuleJson json, Trigger trigger) {
        if (trigger == Trigger.TRADE_OFFERS && (json.has("special") || !json.string("type").equals("add_trade"))) {
            throw new IllegalArgumentException("trade_offers requires add_trade");
        }
        if (trigger == Trigger.JOB_SITE) {
            if (!json.string("type").equals("deny_job_site")) throw new IllegalArgumentException("Invalid job_site effect");
            return context -> context.trade.denied = true;
        }
        if (json.has("special")) {
            var id = json.id("special");
            var configured = CONFIGURED.get(id);
            if (configured != null) return configured.apply(json);
            return context -> {
                var effect = SPECIALS.get(id);
                if (effect != null) effect.accept(context);
            };
        }
        String type = json.string("type");
        if ((trigger == Trigger.TRADE_RESULT && !type.equals("replace_result"))
                || (trigger == Trigger.RESTOCK && !type.equals("no_restock"))) {
            throw new IllegalArgumentException("Invalid effect for " + trigger + ": " + type);
        }
        var target = json.choice("target", "speaker", Target.class);
        return switch (type) {
            case "deny_spawn" -> {
                require(trigger, Trigger.NATURAL_SPAWN, type);
                yield context -> context.trade.denied = true;
            }
            case "say", "say_sequence", "private_message", "trade_dialogue" -> {
                var lines = json.list("lines", JsonElement::getAsString);
                if (lines.isEmpty() || lines.stream().anyMatch(String::isBlank)) throw new IllegalArgumentException("Missing lines");
                int ticks = json.integer("ticks", type.equals("trade_dialogue") ? 40 : 60, 1, 1200);
                if (type.equals("trade_dialogue")) {
                    require(trigger, Trigger.TRADE_OPEN, type);
                    yield context -> context.trade.dialogue(context.rule, lines, ticks);
                }
                if (type.equals("say_sequence")) yield context -> MemeEvents.saySequence(context, target, lines, ticks);
                yield context -> {
                    String line = lines.get(context.level.getRandom().nextInt(lines.size()));
                    if (type.equals("private_message")) {
                        if (context.player != null) context.player.sendSystemMessage(net.minecraft.network.chat.Component.translatable(line));
                    } else {
                        context.targets(target).forEach(villager -> HumorSpeech.say(context.level, villager, line, ticks));
                    }
                };
            }
            case "trade_event_line" -> {
                require(trigger, Trigger.TRADE_OPEN, type);
                var event = json.id("event");
                var line = json.string("line");
                var fallback = json.string("fallback");
                int ticks = json.integer("ticks", 40, 1, 1200);
                yield context -> {
                    var text = RecentEvents.get(context.level, event)
                            .map(name -> Component.translatable(line, name)).orElseGet(() -> Component.translatable(fallback));
                    context.trade.line(context.rule, text, ticks);
                };
            }
            case "player_chat" -> {
                String line = json.string("line");
                yield context -> {
                    if (context.player != null) HumorSpeech.playerChat(context.level, context.player, line);
                };
            }
            case "price" -> {
                require(trigger, Trigger.TRADE_OPEN, type);
                double multiplier = json.number("multiplier", 1, 0.01, 64);
                yield context -> context.trade.multiplier *= multiplier;
            }
            case "add_trade" -> {
                require(trigger, Trigger.TRADE_OFFERS, type);
                var id = json.id("item");
                var fallback = json.has("fallback_item") ? json.id("fallback_item") : id;
                var payment = item(json.has("payment") ? json.id("payment") : Identifier.withDefaultNamespace("emerald"));
                int price = json.integer("price", 1, 1, 99);
                int count = json.integer("count", 1, 1, 99);
                int limit = json.integer("daily_uses", 8, 1, 64);
                yield context -> BuiltInRegistries.ITEM.get(id).or(() -> BuiltInRegistries.ITEM.get(fallback))
                        .map(Holder::value).filter(result -> result != Items.AIR).ifPresent(result -> {
                            var output = new ItemStack(result, count);
                            output.limitSize(output.getMaxStackSize());
                            int cost = Math.min(price, new ItemStack(payment).getMaxStackSize());
                            HumorTrades.addDailyOffer(context, id, new ItemCost(payment, cost), output, limit);
                        });
            }
            case "only_accept_payment" -> {
                require(trigger, Trigger.TRADE_OPEN, type);
                var allowed = items(json, "items");
                var line = json.string("line", "");
                Predicate<MerchantOffer> rejects = offer -> !allowed.test(offer.getBaseCostA())
                        || !offer.getCostB().isEmpty() && !allowed.test(offer.getCostB());
                yield context -> {
                    context.trade.deniedOffers.add(rejects);
                    if (!line.isEmpty() && context.speaker.getOffers().stream().anyMatch(rejects)) {
                        HumorSpeech.say(context.level, context.speaker, line, 60);
                    }
                };
            }
            case "village_fog" -> {
                require(trigger, Trigger.INSIDE_VILLAGE, type);
                yield VillageFog::refresh;
            }
            case "add_offer" -> {
                require(trigger, Trigger.TRADE_OPEN, type);
                var cost = item(json.id("cost"));
                var item = item(json.id("item"));
                int price = json.integer("price", 1, 1, 64);
                int uses = json.integer("uses", 1, 1, 256);
                var name = json.has("name") ? net.minecraft.network.chat.Component.translatable(json.string("name")) : null;
                yield context -> {
                    var stack = new ItemStack(item);
                    if (name != null) stack.set(net.minecraft.core.component.DataComponents.ITEM_NAME, name);
                    context.trade.addOffer(new MerchantOffer(new ItemCost(cost, price), stack, uses, 0, 0));
                };
            }
            case "deny_trade" -> {
                int ticks = json.integer("ticks", 0, 0, 2400000);
                if (json.has("results")) {
                    require(trigger, Trigger.TRADE_OPEN, type);
                    var matches = items(json, "results");
                    yield context -> context.trade.deniedItems.add(matches);
                }
                yield context -> {
                    if (context.trade != null) context.trade.denied = true;
                    if (ticks > 0 && context.player != null) context.targets(target).forEach(villager ->
                            Humor.ban(villager, context.player, context.rule, context.level.getGameTime(), ticks));
                };
            }
            case "no_restock" -> {
                require(trigger, Trigger.RESTOCK, type);
                yield context -> context.trade.denied = true;
            }
            case "replace_result" -> {
                require(trigger, Trigger.TRADE_RESULT, type);
                var item = item(json.id("item"));
                int count = json.integer("count", 1, 1, 99);
                double chance = json.number("chance", 1, 0, 1);
                yield context -> {
                    if (context.trade.replacement.isEmpty() && context.chance(chance)) {
                        var result = new ItemStack(item, count);
                        result.limitSize(result.getMaxStackSize());
                        context.trade.replacement = result;
                    }
                };
            }
            case "give_item", "take_item", "take_emeralds" -> {
                int count = json.integer("count", 1, 1, 4096);
                if (type.equals("give_item")) {
                    var item = item(json.id("item"));
                    yield context -> {
                        if (context.player == null) return;
                        var stack = new ItemStack(item);
                        for (int remaining = count; remaining > 0; remaining -= stack.getMaxStackSize()) {
                            var gift = stack.copyWithCount(Math.min(remaining, stack.getMaxStackSize()));
                            context.player.getInventory().placeItemBackInInventory(gift, net.minecraft.util.Prediction.SERVER_ONLY);
                        }
                    };
                }
                var matches = type.equals("take_emeralds") ? (Predicate<ItemStack>) stack -> stack.is(Items.EMERALD) : items(json, "items");
                yield context -> {
                    if (context.player != null) context.player.getInventory()
                            .clearOrCountMatchingItems(matches, false, count, context.player.inventoryMenu.getCraftSlots());
                };
            }
            case "remember" -> {
                String key = json.string("key");
                var scope = json.choice("scope", "player", Scope.class);
                boolean value = !json.flag("clear");
                yield context -> MemeEvents.remember(context, key, scope, value);
            }
            case "activate_pair" -> {
                int ticks = json.integer("ticks", 160, 1, 2400000);
                yield context -> MemeEvents.activatePair(context, ticks);
            }
            case "angry", "face_player", "jostle", "walk_away" -> {
                int ticks = json.integer("ticks", 100, 1, 1200);
                yield context -> MemeEvents.act(context, target, type, ticks);
            }
            case "fight_player" -> {
                int ticks = json.integer("ticks", 100, 1, 1200);
                String finish = json.has("finish_line") ? json.string("finish_line") : null;
                var damage = json.has("damage_type") ? ResourceKey.create(Registries.DAMAGE_TYPE, json.id("damage_type")) : null;
                yield context -> MemeEvents.startFight(context, target, ticks, finish, damage);
            }
            case "follow_player" -> {
                var lines = json.list("lines", JsonElement::getAsString);
                if (lines.isEmpty() || lines.stream().anyMatch(String::isBlank)) throw new IllegalArgumentException("Missing lines");
                int ticks = json.integer("ticks", 40, 1, 1200);
                yield context -> MemeEvents.follow(context, target, lines, ticks);
            }
            case "lock_door" -> {
                int ticks = json.integer("ticks", 200, 1, 2400000);
                int radius = json.integer("radius", 4, 0, 8);
                yield context -> MemeEvents.lockDoor(context, ticks, radius);
            }
            case "set_block", "remove_block", "spawn_villager" -> {
                var offset = offset(json);
                if (type.equals("spawn_villager")) yield context -> {
                    var pos = context.pos.offset(offset);
                    if (!Decoration.loaded(context.level, pos)) return;
                    var villager = EntityTypes.VILLAGER.spawn(context.level, pos, EntitySpawnReason.COMMAND);
                    if (villager != null) Humor.regionOf(villager);
                };
                var block = type.equals("remove_block") ? Blocks.AIR : block(json.id("block"));
                yield context -> {
                    var pos = context.pos.offset(offset);
                    if (Decoration.loaded(context.level, pos)) context.level.setBlock(pos, block.defaultBlockState(), Block.UPDATE_ALL);
                };
            }
            case "remove_villager" -> context -> context.targets(target).forEach(Villager::discard);
            default -> throw new IllegalArgumentException("Unknown effect " + type);
        };
    }

    private static void require(Trigger actual, Trigger expected, String type) {
        if (actual != expected) throw new IllegalArgumentException(type + " requires " + expected);
    }

    static BlockPos offset(RuleJson json) {
        return new BlockPos(json.integer("x", 0, -64, 64), json.integer("y", 0, -64, 64), json.integer("z", 0, -64, 64));
    }

    static Predicate<ItemStack> items(RuleJson json, String key) {
        var checks = json.list(key, element -> {
            String selector = element.getAsString();
            if (selector.startsWith("#")) {
                var tag = TagKey.create(Registries.ITEM, Identifier.parse(selector.substring(1)));
                return (Predicate<ItemStack>) stack -> stack.is(tag);
            }
            Item item = item(Identifier.parse(selector));
            return (Predicate<ItemStack>) stack -> stack.is(item);
        });
        if (checks.isEmpty()) throw new IllegalArgumentException("Empty " + key);
        return stack -> !stack.isEmpty() && checks.stream().anyMatch(check -> check.test(stack));
    }

    static Predicate<BlockState> blocks(RuleJson json, String key) {
        var checks = json.list(key, element -> {
            String selector = element.getAsString();
            if (selector.startsWith("#")) {
                var tag = TagKey.create(Registries.BLOCK, Identifier.parse(selector.substring(1)));
                return (Predicate<BlockState>) state -> state.is(tag);
            }
            Block block = block(Identifier.parse(selector));
            return (Predicate<BlockState>) state -> state.is(block);
        });
        if (checks.isEmpty()) throw new IllegalArgumentException("Empty " + key);
        return state -> checks.stream().anyMatch(check -> check.test(state));
    }

    static Item item(Identifier id) {
        return BuiltInRegistries.ITEM.get(id).map(Holder::value)
                .orElseThrow(() -> new IllegalArgumentException("Unknown item " + id));
    }

    static Block block(Identifier id) {
        return BuiltInRegistries.BLOCK.get(id).map(Holder::value)
                .orElseThrow(() -> new IllegalArgumentException("Unknown block " + id));
    }
}
