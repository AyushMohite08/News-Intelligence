import React, { useState, useEffect, useCallback } from "react";
import {
  View, Text, FlatList, TouchableOpacity, Image,
  StyleSheet, ActivityIndicator, RefreshControl,
  ScrollView,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { fetchStories, fetchCategories } from "./api";

const SENTIMENT_COLOR = {
  positive: "#16a34a",
  negative: "#dc2626",
  neutral:  "#6b7280",
};

const StoryCard = React.memo(function StoryCard({ story, onPress }) {
  return (
    <TouchableOpacity style={styles.card} onPress={() => onPress(story)}>
      {story.image_url ? (
        <Image source={{ uri: story.image_url }} style={styles.cardImage} />
      ) : (
        <View style={[styles.cardImage, styles.imagePlaceholder]} />
      )}

      <View style={styles.cardBody}>
        {/* Category + sentiment row */}
        <View style={styles.metaRow}>
          <Text style={styles.category}>{story.category}</Text>
          {story.contradiction_flag && (
            <Text style={styles.contradictionBadge}>⚠ Conflicting reports</Text>
          )}
          <View style={[styles.sentimentDot,
            { backgroundColor: SENTIMENT_COLOR[story.sentiment] ?? "#6b7280" }]}
          />
        </View>

        {/* Headline */}
        <Text style={styles.headline} numberOfLines={2}>
          {story.headline}
        </Text>

        {/* Summary */}
        <Text style={styles.summary} numberOfLines={2}>
          {story.summary}
        </Text>

        {/* Sources row */}
        <View style={styles.sourcesRow}>
          {story.domains.slice(0, 3).map(d => (
            <Text key={d} style={styles.sourceChip}>{d.replace(".com","")}</Text>
          ))}
          {story.domain_count > 3 && (
            <Text style={styles.sourceChip}>+{story.domain_count - 3}</Text>
          )}
        </View>
      </View>
    </TouchableOpacity>
  );
});

export default function HomeScreen({ navigation }) {
  const [stories,    setStories]    = useState([]);
  const [categories, setCategories] = useState([]);
  const [activeCategory, setActiveCategory] = useState(null);
  const [loading,    setLoading]    = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async (cat = activeCategory) => {
    try {
      const data = await fetchStories(cat);
      setStories(data);
    } catch (e) {
      console.error("Feed load failed:", e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [activeCategory]);

  useEffect(() => {
    fetchCategories().then(cats => setCategories(["All", ...cats]));
    load();
  }, []);

  const selectCategory = (cat) => {
    const next = cat === "All" ? null : cat;
    setActiveCategory(next);
    setLoading(true);
    load(next);
  };

  const onRefresh = () => {
    setRefreshing(true);
    load();
  };

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#2563eb" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      {/* Category filter bar */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        style={styles.filterBar}
        contentContainerStyle={styles.filterBarContent}
      >
        {categories.map(cat => (
          <TouchableOpacity
            key={cat}
            style={[styles.filterChip,
              (cat === "All" ? !activeCategory : activeCategory === cat)
                && styles.filterChipActive]}
            onPress={() => selectCategory(cat)}
          >
            <Text style={[styles.filterChipText,
              (cat === "All" ? !activeCategory : activeCategory === cat)
                && styles.filterChipTextActive]}>
              {cat}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {/* Story feed */}
      <FlatList
        data={stories}
        keyExtractor={(item, index) => `${item.cluster_id}-${index}`}
        renderItem={({ item }) => (
          <StoryCard
            story={item}
            onPress={s => navigation.navigate("Story", { story: s })}
          />
        )}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
        contentContainerStyle={{ paddingBottom: 24 }}
        ListEmptyComponent={
          <Text style={styles.emptyText}>No stories found.</Text>
        }
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container:     { flex: 1, backgroundColor: "#f8fafc" },
  centered:      { flex: 1, justifyContent: "center", alignItems: "center" },
  filterBar:     { maxHeight: 52, backgroundColor: "#fff",
                   borderBottomWidth: 1, borderBottomColor: "#e2e8f0" },
  filterBarContent: { paddingHorizontal: 12, paddingVertical: 10, gap: 8,
                       flexDirection: "row" },
  filterChip:    { paddingHorizontal: 14, paddingVertical: 6,
                   borderRadius: 20, backgroundColor: "#f1f5f9",
                   borderWidth: 1, borderColor: "#e2e8f0" },
  filterChipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  filterChipText:   { fontSize: 13, color: "#475569", fontWeight: "500" },
  filterChipTextActive: { color: "#fff" },
  card:          { backgroundColor: "#fff", marginHorizontal: 12,
                   marginTop: 12, borderRadius: 12,
                   shadowColor: "#000", shadowOffset: { width: 0, height: 1 },
                   shadowOpacity: 0.06, shadowRadius: 4, elevation: 2 },
  cardImage:     { width: "100%", height: 180, borderTopLeftRadius: 12,
                   borderTopRightRadius: 12 },
  imagePlaceholder: { backgroundColor: "#e2e8f0" },
  cardBody:      { padding: 14 },
  metaRow:       { flexDirection: "row", alignItems: "center",
                   marginBottom: 6, gap: 8 },
  category:      { fontSize: 11, fontWeight: "700", color: "#2563eb",
                   textTransform: "uppercase", letterSpacing: 0.5 },
  contradictionBadge: { fontSize: 11, color: "#b45309",
                         backgroundColor: "#fef3c7", paddingHorizontal: 6,
                         paddingVertical: 2, borderRadius: 4 },
  sentimentDot:  { width: 8, height: 8, borderRadius: 4, marginLeft: "auto" },
  headline:      { fontSize: 16, fontWeight: "700", color: "#0f172a",
                   lineHeight: 22, marginBottom: 6 },
  summary:       { fontSize: 13, color: "#64748b", lineHeight: 19,
                   marginBottom: 10 },
  sourcesRow:    { flexDirection: "row", gap: 6, flexWrap: "wrap" },
  sourceChip:    { fontSize: 11, color: "#94a3b8", backgroundColor: "#f8fafc",
                   paddingHorizontal: 8, paddingVertical: 3,
                   borderRadius: 4, borderWidth: 1, borderColor: "#e2e8f0" },
  emptyText:     { textAlign: "center", marginTop: 60, color: "#94a3b8" },
});