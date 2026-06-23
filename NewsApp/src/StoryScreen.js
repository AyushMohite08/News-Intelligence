import React from "react";
import {
  View, Text, Image, ScrollView, TouchableOpacity,
  StyleSheet, Linking,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

export default function StoryScreen({ route }) {
  const { story } = route.params;

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView>
        {story.image_url && (
          <Image source={{ uri: story.image_url }} style={styles.heroImage} />
        )}

        <View style={styles.body}>
          {/* Category + contradiction */}
          <View style={styles.metaRow}>
            <Text style={styles.category}>{story.category}</Text>
            {story.regions?.length > 0 && (
              <Text style={styles.regions}>{story.regions.join(" · ")}</Text>
            )}
          </View>

          {story.contradiction_flag && (
            <View style={styles.contradictionBox}>
              <Text style={styles.contradictionTitle}>⚠ Conflicting reports</Text>
              <Text style={styles.contradictionNote}>{story.contradiction_note}</Text>
            </View>
          )}

          {/* Headline */}
          <Text style={styles.headline}>{story.headline}</Text>

          {/* Summary */}
          <Text style={styles.summary}>{story.summary}</Text>

          {/* Key points */}
          <Text style={styles.sectionTitle}>Key points</Text>
          {story.bullets?.map((b, i) => (
            <View key={i} style={styles.bulletRow}>
              <Text style={styles.bulletDot}>•</Text>
              <Text style={styles.bulletText}>{b}</Text>
            </View>
          ))}

          {/* Sources */}
          <Text style={styles.sectionTitle}>Sources</Text>
          {story.sources?.map((s, i) => (
            <TouchableOpacity
              key={i}
              style={styles.sourceRow}
              onPress={() => Linking.openURL(s.url)}
            >
              <View style={styles.sourceLeft}>
                <Text style={styles.sourceDomain}>{s.domain}</Text>
                <Text style={styles.sourceTitle} numberOfLines={2}>
                  {s.title}
                </Text>
              </View>
              <Text style={styles.sourceArrow}>↗</Text>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container:     { flex: 1, backgroundColor: "#fff" },
  heroImage:     { width: "100%", height: 220 },
  body:          { padding: 16 },
  metaRow:       { flexDirection: "row", alignItems: "center",
                   gap: 10, marginBottom: 10 },
  category:      { fontSize: 12, fontWeight: "700", color: "#2563eb",
                   textTransform: "uppercase", letterSpacing: 0.5 },
  regions:       { fontSize: 12, color: "#94a3b8" },
  contradictionBox: { backgroundColor: "#fef3c7", borderRadius: 8,
                       padding: 12, marginBottom: 14,
                       borderLeftWidth: 3, borderLeftColor: "#f59e0b" },
  contradictionTitle: { fontWeight: "700", color: "#92400e",
                         fontSize: 13, marginBottom: 4 },
  contradictionNote:  { fontSize: 13, color: "#78350f", lineHeight: 18 },
  headline:      { fontSize: 22, fontWeight: "800", color: "#0f172a",
                   lineHeight: 30, marginBottom: 12 },
  summary:       { fontSize: 15, color: "#475569", lineHeight: 23,
                   marginBottom: 20 },
  sectionTitle:  { fontSize: 13, fontWeight: "700", color: "#0f172a",
                   textTransform: "uppercase", letterSpacing: 0.5,
                   marginBottom: 10, marginTop: 4 },
  bulletRow:     { flexDirection: "row", marginBottom: 8, gap: 8 },
  bulletDot:     { fontSize: 16, color: "#2563eb", lineHeight: 22 },
  bulletText:    { flex: 1, fontSize: 15, color: "#334155", lineHeight: 22 },
  sourceRow:     { flexDirection: "row", alignItems: "center",
                   paddingVertical: 12, borderTopWidth: 1,
                   borderTopColor: "#f1f5f9" },
  sourceLeft:    { flex: 1 },
  sourceDomain:  { fontSize: 12, fontWeight: "700", color: "#2563eb",
                   marginBottom: 2 },
  sourceTitle:   { fontSize: 13, color: "#64748b", lineHeight: 18 },
  sourceArrow:   { fontSize: 18, color: "#94a3b8", marginLeft: 8 },
});