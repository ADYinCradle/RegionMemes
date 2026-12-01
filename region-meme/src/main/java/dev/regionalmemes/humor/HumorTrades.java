package dev.regionalmemes.humor;

import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.Predicate;
import net.minecraft.network.chat.Component;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.RandomSource;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.Merchant;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class HumorTrades {
    public static final class Policy {
        double multiplier = 1;
        boolean denied;
        final List<Predicate<ItemStack>> deniedItems = new ArrayList<>();
        final List<Predicate<MerchantOffer>> deniedOffers = new ArrayList<>();
        final List<Line> lines = new ArrayList<>();
        final List<AdditionalOffer> additions = new ArrayList<>();
        ItemStack replacement = ItemStack.EMPTY;
        ItemStack completedResult = ItemStack.EMPTY;
        long seed;
        private int roll;

        void dialogue(Identifier rule, List<String> keys, int ticks) {
            keys.forEach(key -> line(rule, Component.translatable(key), ticks));
        }

        void line(Identifier rule, Component text, int ticks) {
            lines.add(new Line(rule, text, ticks));
        }

        void addOffer(MerchantOffer offer) {
            additions.add(new AdditionalOffer(offer, 0, null));
        }

        boolean chance(Meme.Context context, double chance) {
            return RandomSource.create(seed ^ context.rule().hashCode() * 0x9E3779B97F4A7C15L ^ roll++).nextDouble() < chance;
        }

        public int price(MerchantOffer offer) {
            var original = offer.getCostA();
            return Math.clamp((int) Math.ceil(original.getCount() * multiplier), 1, original.getMaxStackSize());
        }
    }

    record Line(Identifier rule, Component text, int ticks) {}
    record AdditionalOffer(MerchantOffer offer, long day, Runnable saveUses, String stockKey) {
        AdditionalOffer(MerchantOffer offer, long day, Runnable saveUses) { this(offer, day, saveUses, null); }

        boolean available(long currentDay) { return saveUses == null || day == currentDay; }
    }
    private record Pending(UUID villager, Policy policy, int next, long at) {}
    private static final Map<ServerLevel, Map<UUID, Pending>> DIALOGUES = new WeakHashMap<>();
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, "regional_memes");
    private static final java.util.function.Supplier<AttachmentType<CompoundTag>> STOCK = ATTACHMENTS.register("trade_stock",
            () -> AttachmentType.builder(() -> new CompoundTag()).serialize(CompoundTag.CODEC.fieldOf("stock")).build());

    static void register(IEventBus bus) { ATTACHMENTS.register(bus); }

    public interface Access {
        void regionalMemes$resume(ServerPlayer player, Policy policy);
    }

    public interface MenuAccess {
        Merchant regionalMemes$trader();
    }

    private static Village village(ServerLevel level, Villager villager) {
        return Villages.get(level).at(villager.blockPosition(), 0).orElseGet(() ->
                Humor.villageAt(level, villager.blockPosition()).orElse(null));
    }

    public static boolean onInteract(ServerPlayer player, Villager villager) {
        if (!Humor.enabled() || !(villager.level() instanceof ServerLevel level)) return false;
        if (FeudRules.respond(level, player, villager)) return true;
        var village = village(level, villager);
        return village != null && MemeEvents.run(Meme.Trigger.INTERACT, level, village, player, villager, null).denied;
    }

    public static boolean hasAddedTrades(ServerPlayer player, Villager villager) {
        if (!Humor.enabled() || !(villager.level() instanceof ServerLevel level)) return false;
        return !addedOffers(level, village(level, villager), player, villager).isEmpty();
    }

    private static List<AdditionalOffer> addedOffers(ServerLevel level, Village village, ServerPlayer player, Villager villager) {
        return MemeEvents.run(Meme.Trigger.TRADE_OFFERS, level, village, player, villager, null, 0).additions;
    }

    public static Policy beforeOpen(ServerPlayer player, Villager villager) {
        if (!Humor.enabled() || !(villager.level() instanceof ServerLevel level)) return new Policy();
        if (Humor.banned(villager, player, level.getGameTime())) {
            player.sendSystemMessage(Component.translatable("meme.regional_memes.trade_refused"));
            return null;
        }
        var village = village(level, villager);
        if (village == null) return new Policy();
        var dialogues = DIALOGUES.computeIfAbsent(level, key -> new java.util.HashMap<>());
        if (dialogues.values().stream().anyMatch(pending -> pending.villager.equals(villager.getUUID()))) return null;
        dialogues.remove(player.getUUID());
        var policy = MemeEvents.run(Meme.Trigger.TRADE_OPEN, level, village, player, villager, null);
        if (policy.denied || villager.getOffers().stream().allMatch(offer -> denied(policy, offer))
                && policy.additions.stream().allMatch(extra -> denied(policy, extra.offer))
                && addedOffers(level, village, player, villager).stream().allMatch(extra -> denied(policy, extra.offer))) {
            player.sendSystemMessage(Component.translatable("meme.regional_memes.trade_refused"));
            return null;
        }
        if (policy.lines.isEmpty()) return policy;
        var line = policy.lines.getFirst();
        HumorSpeech.say(level, villager, line.text, line.ticks);
        dialogues.put(player.getUUID(), new Pending(villager.getUUID(), policy, 1, level.getGameTime() + line.ticks));
        return null;
    }

    static void tick(ServerLevel level) {
        var dialogues = DIALOGUES.get(level);
        if (dialogues == null || dialogues.isEmpty()) return;
        var iterator = dialogues.entrySet().iterator();
        while (iterator.hasNext()) {
            var entry = iterator.next();
            var pending = entry.getValue();
            if (!(level.getEntity(entry.getKey()) instanceof ServerPlayer player)
                    || !(level.getEntity(pending.villager) instanceof Villager villager)
                    || !valid(player, villager) || player.containerMenu != player.inventoryMenu
                    || Humor.banned(villager, player, level.getGameTime())
                    || !Humor.enabled() || pending.policy.lines.stream().anyMatch(line ->
                            !Humor.enabled(line.rule) || !HumorData.memes.containsKey(line.rule))) {
                iterator.remove();
                continue;
            }
            if (level.getGameTime() < pending.at) continue;
            if (pending.next == pending.policy.lines.size()) {
                iterator.remove();
                ((Access) villager).regionalMemes$resume(player, pending.policy);
            } else {
                var line = pending.policy.lines.get(pending.next);
                HumorSpeech.say(level, villager, line.text, line.ticks);
                entry.setValue(new Pending(pending.villager, pending.policy, pending.next + 1, level.getGameTime() + line.ticks));
            }
        }
    }

    private static boolean valid(ServerPlayer player, Villager villager) {
        return player.isAlive() && !player.isSpectator() && villager.isAlive() && !villager.isSleeping()
                && !villager.isTrading() && player.isWithinEntityInteractionRange(villager, 0);
    }

    public static boolean rests(Villager villager) {
        if (!Humor.enabled() || !(villager.level() instanceof ServerLevel level)) return true;
        var village = Villages.get(level).at(villager.blockPosition(), 0).orElse(null);
        long seed = level.getSeed() ^ villager.getUUID().getLeastSignificantBits() ^ MemeEvents.day(level);
        return village == null || !MemeEvents.run(Meme.Trigger.RESTOCK, level, village, null, villager, null, seed).denied;
    }

    public static void open(Villager villager, Player player, Component title, int professionLevel, Policy policy) {
        if (!Humor.enabled() || !(player instanceof ServerPlayer server) || !(villager.level() instanceof ServerLevel level)
                || village(level, villager) == null) {
            villager.openTradingScreen(player, title, professionLevel);
            return;
        }
        var session = new Session(villager, server, level, policy);
        if (session.offers.isEmpty()) {
            villager.setTradingPlayer(null);
            return;
        }
        var container = player.openMenu(new SimpleMenuProvider((id, inventory, opener) ->
                new MerchantMenu(id, inventory, session), title));
        if (container.isPresent()) {
            player.sendMerchantOffers(container.getAsInt(), session.offers, professionLevel, session.getVillagerXp(),
                    session.showProgressBar(), session.canRestock());
        } else {
            villager.setTradingPlayer(null);
        }
    }

    public static void refresh(Villager villager, Player player, int menuId, MerchantOffers offers,
            int professionLevel, int xp, boolean progress, boolean restocks) {
        if (player.containerMenu instanceof MerchantMenu menu
                && ((MenuAccess) menu).regionalMemes$trader() instanceof Session session && session.villager == villager) {
            session.rebuild();
            menu.updateSellItem();
            offers = session.offers;
        }
        player.sendMerchantOffers(menuId, offers, professionLevel, xp, progress, restocks);
    }

    public static ItemStack assemble(Merchant merchant, MerchantOffer offer) {
        return merchant instanceof Session session ? session.result(offer) : offer.assemble();
    }

    public static Merchant soundSource(Merchant merchant) {
        return merchant instanceof Session session ? session.villager : merchant;
    }

    public static void select(Merchant merchant, int index) {
        if (merchant instanceof Session session && index >= 0 && index < session.offers.size()) {
            MemeEvents.run(Meme.Trigger.TRADE_SELECT, session.level, village(session.level, session.villager),
                    session.player, session.villager, session.offers.get(index));
        }
    }

    private static boolean denied(Policy policy, MerchantOffer offer) {
        return policy.deniedItems.stream().anyMatch(check -> check.test(offer.getResult()))
                || policy.deniedOffers.stream().anyMatch(check -> check.test(offer));
    }

    static void addDailyOffer(Meme.Context context, Identifier item, ItemCost payment, ItemStack result, int limit) {
        var villager = context.speaker();
        if (villager == null) return;
        long day = MemeEvents.day(context.level());
        var key = context.rule() + "/" + item;
        int uses = Math.clamp(stock(villager, day).getIntOr(key, 0), 0, limit);
        var offer = new MerchantOffer(payment, Optional.empty(), result, uses, limit, 0, 0);
        var addition = new AdditionalOffer(offer, day, () -> {
            var stock = stock(villager, day);
            stock.putInt(key, offer.getUses());
            ((IAttachmentHolder) villager).setData(STOCK, stock);
        }, key);
        var additions = context.trade().additions;
        for (int i = 0; i < additions.size(); i++) {
            if (key.equals(additions.get(i).stockKey)) {
                additions.set(i, addition);
                return;
            }
        }
        additions.add(addition);
    }

    private static CompoundTag stock(Villager villager, long day) {
        var data = ((IAttachmentHolder) villager).getExistingDataOrNull(STOCK);
        if (data != null && data.getLongOr("day", Long.MIN_VALUE) == day) return data.copy();
        var empty = new CompoundTag();
        empty.putLong("day", day);
        return empty;
    }

    private static final class Session implements Merchant {
        private final Villager villager;
        private final ServerPlayer player;
        private final ServerLevel level;
        private final Policy policy;
        private final Object rules = HumorData.memes;
        private final List<? extends String> disabled = List.copyOf(Humor.disabledIds());
        private final long day;
        private MerchantOffers offers;
        private final Map<MerchantOffer, MerchantOffer> original = new IdentityHashMap<>();
        private List<AdditionalOffer> additions = List.of();
        private MerchantOffer assembledOffer;
        private ItemStack assembledResult = ItemStack.EMPTY;

        Session(Villager villager, ServerPlayer player, ServerLevel level, Policy policy) {
            this.villager = villager;
            this.player = player;
            this.level = level;
            this.policy = policy;
            this.day = MemeEvents.day(level);
            rebuild();
        }

        void rebuild() {
            offers = new MerchantOffers();
            original.clear();
            boolean enabled = Humor.enabled();
            for (var offer : villager.getOffers()) {
                if (enabled && denied(policy, offer)) continue;
                var copy = offer.copy();
                if (enabled && policy.multiplier != 1) {
                    int vanilla = offer.getCostA().getCount();
                    int target = policy.price(offer);
                    int demand = Math.max(0, net.minecraft.util.Mth.floor(
                            offer.getBaseCostA().getCount() * offer.getDemand() * offer.getPriceMultiplier()));
                    if (vanilla != target) copy.setSpecialPriceDiff(target - offer.getBaseCostA().getCount() - demand);
                }
                original.put(copy, offer);
                offers.add(copy);
            }
            long currentDay = MemeEvents.day(level);
            if (enabled && day == currentDay) {
                additions = new ArrayList<>();
                addedOffers(level, village(level, villager), player, villager).stream()
                        .filter(extra -> !denied(policy, extra.offer)).forEach(additions::add);
                additions.addAll(policy.additions);
            }
            if (enabled) for (var addition : additions) {
                if (!addition.available(currentDay) || denied(policy, addition.offer)) continue;
                if (addition.saveUses == null) {
                    offers.add(addition.offer);
                } else {
                    var copy = addition.offer.copy();
                    original.put(copy, addition.offer);
                    offers.add(copy);
                }
            }
        }

        ItemStack result(MerchantOffer offer) {
            var source = original.get(offer);
            if (source == null || !Humor.enabled()
                    || additions.stream().anyMatch(extra -> extra.stockKey != null && extra.offer == source)) {
                return assembled(offer, offer.assemble());
            }
            var village = HumorTrades.village(level, villager);
            long seed = level.getSeed() ^ player.getUUID().getLeastSignificantBits() ^ villager.getUUID().getMostSignificantBits()
                    ^ villager.getOffers().indexOf(source) * 0x9E3779B97F4A7C15L
                    ^ source.getUses() * 0xD1B54A32D192ED03L;
            var result = MemeEvents.run(Meme.Trigger.TRADE_RESULT, level, village, player, villager, source, seed).replacement;
            return assembled(offer, result.isEmpty() ? offer.assemble() : result);
        }

        private ItemStack assembled(MerchantOffer offer, ItemStack result) {
            assembledOffer = offer;
            assembledResult = result.copy();
            return result;
        }

        @Override public void setTradingPlayer(Player player) { villager.setTradingPlayer(player); }
        @Override public Player getTradingPlayer() { return villager.getTradingPlayer(); }
        @Override public MerchantOffers getOffers() { return offers; }
        @Override public void overrideOffers(MerchantOffers offers) { }

        @Override
        public void notifyTrade(MerchantOffer offer) {
            var source = original.get(offer);
            var traded = source == null ? offer : source;
            var addition = additions.stream().filter(extra -> extra.offer == traded).findFirst().orElse(null);
            if (source == null && addition == null) return;
            var result = assembledOffer == offer ? assembledResult : offer.getResult();
            if (source != null) villager.notifyTrade(source);
            offer.increaseUses();
            if (addition != null && addition.saveUses != null) addition.saveUses.run();
            MemeEvents.run(Meme.Trigger.TRADE_COMPLETE, level, HumorTrades.village(level, villager), player, villager,
                    traded, level.getRandom().nextLong(), result);
        }

        @Override public void notifyTradeUpdated(ItemStack stack) { villager.notifyTradeUpdated(stack); }
        @Override public int getVillagerXp() { return villager.getVillagerXp(); }
        @Override public void overrideXp(int xp) { villager.overrideXp(xp); }
        @Override public boolean showProgressBar() { return villager.showProgressBar(); }
        @Override public SoundEvent getNotifyTradeSound() { return villager.getNotifyTradeSound(); }
        @Override public boolean canRestock() { return villager.canRestock(); }
        @Override public boolean isClientSide() { return false; }
        @Override public boolean stillValid(Player player) {
            return Humor.enabled() && HumorData.memes == rules && Humor.disabledIds().equals(disabled)
                    && additions.stream().allMatch(offer -> offer.available(MemeEvents.day(level)))
                    && !Humor.banned(villager, this.player, level.getGameTime()) && villager.stillValid(player);
        }
    }

    private HumorTrades() {}
}
