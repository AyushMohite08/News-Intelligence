import React from "react";
import { NavigationContainer } from "@react-navigation/native";
// import { createStackNavigator } from "@react-navigation/stack";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import HomeScreen from "./src/HomeScreen";
import StoryScreen from "./src/StoryScreen";

// const Stack = createStackNavigator();
const Stack = createNativeStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerStyle:     { backgroundColor: "#fff" },
          headerTintColor: "#0f172a",
          headerTitleStyle: { fontWeight: "700" },
        }}
      >
        <Stack.Screen
          name="Home"
          component={HomeScreen}
          options={{ title: "News Intelligence" }}
        />
        <Stack.Screen
          name="Story"
          component={StoryScreen}
          options={({ route }) => ({
            title: route.params.story.category,
          })}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}