using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public static class RestCheck
    {
        // Run in an isolated project with -batchmode -resttest FOLDER,
        // without -quit. The runtime test exits the editor.
        public static void Prepare()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException();
            PlayerSettings.productName = "Sheru Cafe Tests";
            SceneBuilder.Build();
            AssetDatabase.SaveAssets();
            Run();
        }

        public static void Run()
        {
            if (!Application.isBatchMode) throw new System.InvalidOperationException();
            EditorSceneManager.OpenScene(SceneBuilder.ScenePath);
            EditorApplication.EnterPlaymode();
        }
    }
}
